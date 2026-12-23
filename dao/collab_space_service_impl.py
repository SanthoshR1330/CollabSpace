from contextlib import contextmanager

import pyodbc

from dao.memory_service import InMemoryCollabSpaceService
from entity.document_snapshot import DocumentSnapshot
from entity.session import Session
from util.db_connection import DBConnection


class CollabSpaceServiceImpl(InMemoryCollabSpaceService):
    """Same rules as the in-memory service, with every change saved to SQL Server.

    One shared connection is used, so every database call holds self._lock.
    """

    connection = None

    def __init__(self):
        CollabSpaceServiceImpl.connection = DBConnection.get_connection()
        super().__init__(self._load_documents())
        self.user_ids = self._load_user_ids()

    def _load_documents(self):
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT d.DocumentID, s.SnapshotContent FROM [Document] d "
            "OUTER APPLY (SELECT TOP 1 SnapshotContent FROM DocumentSnapshot "
            "WHERE DocumentID = d.DocumentID ORDER BY SnapshotID DESC) s")
        return {row[0]: row[1] or "" for row in cursor.fetchall()}

    def _load_user_ids(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT UserID FROM [User] ORDER BY UserID")
        return [row[0] for row in cursor.fetchall()]

    @contextmanager
    def _transaction(self):
        cursor = self.connection.cursor()
        try:
            yield cursor
            self.connection.commit()
        except pyodbc.Error as error:
            self.connection.rollback()
            raise RuntimeError("Database operation failed") from error

    def open_session(self, document_id, user_id):
        with self._lock:
            self._check_document(document_id)
            with self._transaction() as cursor:
                cursor.execute(
                    "INSERT INTO [Session](DocumentID, UserID) "
                    "OUTPUT INSERTED.SessionID, INSERTED.ConnectedAt VALUES (?, ?)",
                    document_id, user_id)
                session_id, connected_at = cursor.fetchone()
            session = Session(session_id, document_id, user_id, connected_at, connected_at)
            self.sessions[session_id] = session
            return session

    def close_session(self, session_id, status="Closed"):
        with self._lock:
            super().close_session(session_id, status)
            with self._transaction() as cursor:
                cursor.execute("UPDATE [Session] SET Status = ? WHERE SessionID = ?",
                               status, session_id)

    def merge_batch(self, document_id, operations, base_versions=None):
        with self._lock:
            self._check_document(document_id)
            old_text, old_version = self.texts[document_id], self.version(document_id)
            text = super().merge_batch(document_id, operations, base_versions)
            rows = [(op.document_id, op.session_id, op.op_type, op.position_index,
                     op.content, op.applied_at) for op in operations if op.content]
            try:
                with self._transaction() as cursor:
                    if rows:
                        cursor.executemany(
                            "INSERT INTO EditOperation(DocumentID, SessionID, OpType, "
                            "PositionIndex, Content, AppliedAt) VALUES (?, ?, ?, ?, ?, ?)",
                            rows)
                        cursor.executemany(
                            "UPDATE [Session] SET LastSeenAt = SYSDATETIME() WHERE SessionID = ?",
                            [(row[1],) for row in rows])
            except RuntimeError:
                self.texts[document_id] = old_text
                del self.history[document_id][old_version:]
                raise
            return text

    def list_snapshots(self, document_id):
        with self._lock:
            self._check_document(document_id)
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT TOP 10 SnapshotID, TakenAt FROM DocumentSnapshot "
                "WHERE DocumentID = ? ORDER BY SnapshotID DESC", document_id)
            return [(row[0], row[1]) for row in cursor.fetchall()]

    def take_snapshot(self, document_id):
        with self._lock:
            snapshot = super().take_snapshot(document_id)
            del self.snapshots[snapshot.snapshot_id]
            with self._transaction() as cursor:
                cursor.execute(
                    "INSERT INTO DocumentSnapshot(DocumentID, SnapshotContent) "
                    "OUTPUT INSERTED.SnapshotID VALUES (?, ?)",
                    document_id, snapshot.snapshot_content)
                snapshot.snapshot_id = cursor.fetchone()[0]
            self.snapshots[snapshot.snapshot_id] = snapshot
            return snapshot

    def restore_version(self, document_id, snapshot_id):
        with self._lock:
            self._check_document(document_id)
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT SnapshotContent FROM DocumentSnapshot "
                "WHERE SnapshotID = ? AND DocumentID = ?", snapshot_id, document_id)
            row = cursor.fetchone()
            if row is None:
                raise ValueError(f"Snapshot {snapshot_id} not found for this document")
            self.snapshots[snapshot_id] = DocumentSnapshot(snapshot_id, document_id, row[0])
            text = super().restore_version(document_id, snapshot_id)
            self.take_snapshot(document_id)   # so the restored text survives a restart
            return text
