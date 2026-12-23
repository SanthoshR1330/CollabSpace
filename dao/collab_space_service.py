from abc import ABC, abstractmethod


class ICollabSpaceService(ABC):
    @abstractmethod
    def open_session(self, document_id, user_id):
        """Register a new editing session."""

    @abstractmethod
    def close_session(self, session_id):
        """End a session."""

    @abstractmethod
    def submit_operation(self, session_id, op):
        """Accept an edit from a session."""

    @abstractmethod
    def merge_operation(self, document_id, op):
        """Merge an edit into the shared document."""

    @abstractmethod
    def get_document_snapshot(self, document_id):
        """Return the current merged content."""

    @abstractmethod
    def lock_section(self, document_id, start_index, end_index, session_id):
        """Lock a section."""

    @abstractmethod
    def unlock_section(self, document_id, start_index, end_index):
        """Release a section lock."""

    @abstractmethod
    def restore_version(self, document_id, snapshot_id):
        """Restore an earlier snapshot."""
