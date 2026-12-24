import queue
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime

from entity.edit_operation import DeleteOperation, InsertOperation
from exception.errors import SectionLockedError, SessionExpiredError


class Pipeline:
    def __init__(self, service, editors=30, sweep_seconds=30):
        self.service = service
        self.events = queue.Queue(maxsize=1000)
        self.stop_event = threading.Event()
        self.held = set()   # documents being edited by hand
        self.pool = ThreadPoolExecutor(max_workers=16)
        self.sweep_seconds = sweep_seconds
        self.latencies, self.inboxes, self.merged = [], {}, 0
        manual = getattr(service, "manual_documents", {})
        documents = [d for d in service.texts if d not in manual]
        # A database has real users; the in-memory demo can use any number
        users = getattr(service, "user_ids", None) or list(range(1, editors + 1))
        self.sessions = [service.open_session(documents[i % len(documents)], users[(i + i // len(documents)) % len(users)])
                         for i in range(editors)]

    def produce(self, session):
        while not self.stop_event.wait(random.uniform(0.1, 0.4)):
            if session.document_id in self.held:
                session.last_seen_at = datetime.now()   # heartbeat while waiting
                continue
            document_id = session.document_id
            version = self.service.version(document_id)
            text = self.service.get_document_snapshot(document_id)
            position = random.randint(0, len(text))
            if position < len(text) and random.random() < 0.3:
                op = DeleteOperation(position_index=position, content=text[position])
            else:
                op = InsertOperation(position_index=position, content=random.choice("abcde "))
            submitted = time.perf_counter()
            try:
                self.service.submit_operation(session.session_id, op)
            except (SessionExpiredError, SectionLockedError):
                continue
            self.events.put((op, version, submitted))

    def consume(self):
        while not (self.stop_event.is_set() and self.events.empty()):
            try:
                batch = [self.events.get(timeout=0.05)]
            except queue.Empty:
                continue
            while not self.events.empty():
                batch.append(self.events.get())
            by_document = {}
            for item in batch:
                by_document.setdefault(item[0].document_id, []).append(item)
            for document_id, items in by_document.items():
                text = self.service.merge_batch(
                    document_id, [i[0] for i in items], [i[1] for i in items])
                self.broadcast(document_id, text, items)
                self.merged += len(items)

    def broadcast(self, document_id, text, items):
        others = [s for s in self.sessions
                  if s.document_id == document_id and s.status == "Active"]

        def send(session):
            self.inboxes[session.session_id] = text

        wait([self.pool.submit(send, s) for s in others])
        done = time.perf_counter()
        self.latencies.extend(done - submitted for _, _, submitted in items)

    def presence(self):
        def editors_of(document_id):
            return document_id, [s.user_id for s in list(self.service.sessions.values())
                                 if s.document_id == document_id and s.status == "Active"]

        futures = [self.pool.submit(editors_of, d) for d in self.service.texts]
        return dict(f.result() for f in futures)

    def sweep(self):
        while not self.stop_event.wait(self.sweep_seconds):
            self.service.close_stale_sessions()

    def run(self, seconds):
        producers = [threading.Thread(target=self.produce, args=(s,)) for s in self.sessions]
        consumer = threading.Thread(target=self.consume)
        sweeper = threading.Thread(target=self.sweep)
        for thread in producers + [consumer, sweeper]:
            thread.start()
        time.sleep(seconds)
        self.stop_event.set()
        for thread in producers + [consumer, sweeper]:
            thread.join()
