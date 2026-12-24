import threading
import time

from dao.collab_space_service_impl import CollabSpaceServiceImpl
from dao.pipeline import Pipeline
from exception.errors import DocumentNotFoundError, SessionExpiredError
from main.two_user_edit import choose_document, edit_document


class MainModule:
    def __init__(self):
        self.service = CollabSpaceServiceImpl()
        self.pipeline = Pipeline(self.service, editors=30)
        targets = [(self.pipeline.consume, ()), (self.pipeline.sweep, ())]
        targets += [(self.pipeline.produce, (s,)) for s in self.pipeline.sessions]
        self.threads = [threading.Thread(target=t, args=a, daemon=True) for t, a in targets]

    def dashboard(self):
        print("Live dashboard. Press Ctrl+C for the menu.")
        previous, since = self.pipeline.merged, time.time()
        try:
            while True:
                time.sleep(3)
                merged, now = self.pipeline.merged, time.time()
                print("\n" + "=" * 50)
                print(f"Operations merged per second: {(merged - previous) / (now - since):.0f}")
                previous, since = merged, now
                print("Live presence (document: user IDs)")
                for document_id, users in sorted(self.pipeline.presence().items()):
                    print(f"  {document_id}: {users}")
                recent = sorted(self.service.last_active.copy().items(),
                                key=lambda item: item[1], reverse=True)[:5]
                print("5 most recently active documents:",
                      [document_id for document_id, _ in recent])
        except KeyboardInterrupt:
            print()

    def show_document(self):
        document_id = choose_document(self.service)
        print("Content:", self.service.get_document_snapshot(document_id))

    def save_snapshot(self):
        snapshot = self.service.take_snapshot(choose_document(self.service))
        print("Saved snapshot", snapshot.snapshot_id)

    def restore(self):
        document_id = choose_document(self.service)
        for snapshot_id, taken_at in self.service.list_snapshots(document_id):
            content = self.service.snapshot_text(snapshot_id)
            print(f"  Snapshot {snapshot_id} ({taken_at:%H:%M:%S}): {content[:60]}")
        snapshot_id = int(input("Snapshot ID to restore: "))
        print("Restored:", self.service.restore_version(document_id, snapshot_id))

    def run(self):
        for thread in self.threads:
            thread.start()
        actions = {"1": self.dashboard, "2": lambda: edit_document(self.service),
                   "3": self.show_document, "4": self.save_snapshot, "5": self.restore}
        try:
            self.dashboard()
            while True:
                print("\n1 Dashboard  2 Edit (1 or 2 persons)  3 Show document  "
                      "4 Save snapshot  5 Restore  6 Exit")
                choice = input("Choice: ").strip()
                if choice == "6":
                    break
                try:
                    actions.get(choice, lambda: print("Choose 1 to 6."))()
                except (DocumentNotFoundError, SessionExpiredError, ValueError, RuntimeError) as error:
                    print("Error:", error)
        except (KeyboardInterrupt, EOFError):
            print()
        finally:
            self.shutdown()

    def shutdown(self):
        print("Saving and closing...")
        self.pipeline.stop_event.set()
        for thread in self.threads:
            thread.join(timeout=5)
        for document_id in self.service.texts:
            self.service.take_snapshot(document_id)
        for session in self.pipeline.sessions:
            self.service.close_session(session.session_id)


if __name__ == "__main__":
    MainModule().run()
