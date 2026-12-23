import itertools
import threading
from datetime import datetime, timedelta

from dao.analytics import get_stale_sessions
from dao.collab_space_service import ICollabSpaceService
from dao.merge import merge_concurrent
from entity.document_snapshot import DocumentSnapshot
from entity.session import Session
from exception.errors import (DocumentNotFoundError, SectionLockedError,
                              SessionExpiredError)


class InMemoryCollabSpaceService(ICollabSpaceService):
    def __init__(self, documents=None, timeout=timedelta(minutes=2)):
        self.texts = dict(documents or {})
        self.history = {d: [] for d in self.texts}   # one entry per merged batch
        self.sessions, self.locks, self.snapshots = {}, {}, {}
        self.last_active = {}
        self.timeout = timeout
        self._ids = itertools.count(1)
        self._lock = threading.RLock()

    def _check_document(self, document_id):
        if document_id not in self.texts:
            raise DocumentNotFoundError(document_id)

    def _active_session(self, session_id):
        session = self.sessions.get(session_id)
        if session and session.status == "Active":
            if datetime.now() - session.last_seen_at < self.timeout:
                return session
            self.close_session(session_id, "Expired")
        raise SessionExpiredError(session_id)

    def open_session(self, document_id, user_id):
        with self._lock:
            self._check_document(document_id)
            now = datetime.now()
            session = Session(next(self._ids), document_id, user_id, now, now)
            self.sessions[session.session_id] = session
            return session

    def close_session(self, session_id, status="Closed"):
        with self._lock:
            session = self.sessions.get(session_id)
            if session is None:
                raise SessionExpiredError(session_id)
            session.status = status
            held = self.locks.get(session.document_id, [])
            held[:] = [lock for lock in held if lock[2] != session_id]

    def close_stale_sessions(self):
        with self._lock:
            stale = get_stale_sessions(self.sessions.values(), datetime.now(), self.timeout)
            for session in stale:
                self.close_session(session.session_id, "Expired")
            return len(stale)

    def submit_operation(self, session_id, op):
        """Check the session and locks. Returns the operation, ready to merge."""
        with self._lock:
            session = self._active_session(session_id)
            session.last_seen_at = datetime.now()
            op.session_id, op.document_id = session_id, session.document_id
            end = op.position_index + (len(op.content) if op.op_type == "DELETE" else 0)
            for start, stop, owner in self.locks.get(op.document_id, []):
                if owner != session_id and op.position_index <= stop and end >= start:
                    raise SectionLockedError(op.document_id)
            return op

    def merge_operation(self, document_id, op):
        return self.merge_batch(document_id, [op])

    def version(self, document_id):
        return len(self.history[document_id])

    def merge_batch(self, document_id, operations, base_versions=None):
        with self._lock:
            self._check_document(document_id)
            text = self.texts[document_id]
            if base_versions:
                for op, base in zip(operations, base_versions):
                    self._rebase(op, self.history[document_id][base:], text)
            self.texts[document_id] = merge_concurrent(text, operations)
            inserts, deleted = [], set()
            for op in operations:
                op.applied_at = datetime.now()
                op.record(inserts, deleted)
            self.history[document_id].append((inserts, deleted))
            self.last_active[document_id] = datetime.now()
            return self.texts[document_id]

    def _rebase(self, op, missed_batches, text):
        """Shift an edit made on an older version of the document."""
        position = op.position_index
        for inserts, deleted in missed_batches:
            added = sum(len(c) for p, _, c in inserts if p <= position)
            position += added - sum(1 for i in deleted if i < position)
        op.position_index = max(position, 0)
        if op.op_type == "DELETE":
            op.content = text[op.position_index:op.position_index + len(op.content)]

    def get_document_snapshot(self, document_id):
        with self._lock:
            self._check_document(document_id)
            return self.texts[document_id]

    def take_snapshot(self, document_id):
        with self._lock:
            snapshot = DocumentSnapshot(next(self._ids), document_id,
                                        self.get_document_snapshot(document_id), datetime.now())
            self.snapshots[snapshot.snapshot_id] = snapshot
            return snapshot

    def lock_section(self, document_id, start_index, end_index, session_id):
        with self._lock:
            self._check_document(document_id)
            self._active_session(session_id)
            held = self.locks.setdefault(document_id, [])
            if any(start_index <= stop and end_index >= start and owner != session_id
                   for start, stop, owner in held):
                raise SectionLockedError(document_id)
            held.append((start_index, end_index, session_id))

    def unlock_section(self, document_id, start_index, end_index):
        with self._lock:
            self._check_document(document_id)
            held = self.locks.get(document_id, [])
            held[:] = [l for l in held if (l[0], l[1]) != (start_index, end_index)]

    def restore_version(self, document_id, snapshot_id):
        with self._lock:
            self._check_document(document_id)
            snapshot = self.snapshots.get(snapshot_id)
            if snapshot is None or snapshot.document_id != document_id:
                raise ValueError(f"Snapshot {snapshot_id} not found for this document")
            # Recorded as delete-all then insert, so older pending edits can be shifted
            old = self.texts[document_id]
            self.texts[document_id] = snapshot.snapshot_content
            self.history[document_id].append(
                ([(0, 0, snapshot.snapshot_content)], set(range(len(old)))))
            return self.texts[document_id]
