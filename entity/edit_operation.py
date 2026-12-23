from abc import ABC, abstractmethod


class EditOperation(ABC):
    def __init__(self, operation_id=None, document_id=None, session_id=None, position_index=0, content="", applied_at=None):
        self.operation_id = operation_id
        self.document_id = document_id
        self.session_id = session_id
        self.position_index = position_index
        self.content = content
        self.applied_at = applied_at

    @property
    def operation_id(self):
        return self._operation_id

    @operation_id.setter
    def operation_id(self, value):
        self._operation_id = value

    @property
    def document_id(self):
        return self._document_id

    @document_id.setter
    def document_id(self, value):
        self._document_id = value

    @property
    def session_id(self):
        return self._session_id

    @session_id.setter
    def session_id(self, value):
        self._session_id = value

    @property
    def position_index(self):
        return self._position_index

    @position_index.setter
    def position_index(self, value):
        if value < 0:
            raise ValueError("position_index cannot be negative")
        self._position_index = value

    @property
    def content(self):
        return self._content

    @content.setter
    def content(self, value):
        if len(value) > 500:
            raise ValueError("content is limited to 500 characters")
        self._content = value

    @property
    def applied_at(self):
        return self._applied_at

    @applied_at.setter
    def applied_at(self, value):
        self._applied_at = value

    def __repr__(self):
        return f"{type(self).__name__}({vars(self)})"

    @property
    @abstractmethod
    def op_type(self):
        """'INSERT' or 'DELETE'."""

    @abstractmethod
    def apply(self, text):
        """Return the text after this operation."""

    @abstractmethod
    def record(self, inserts, deleted):
        """Note this change against the shared base text, for merging."""


class InsertOperation(EditOperation):
    @property
    def op_type(self):
        return "INSERT"

    def apply(self, text):
        pos = min(self.position_index, len(text))
        return text[:pos] + self.content + text[pos:]

    def record(self, inserts, deleted):
        inserts.append((self.position_index, self.session_id or 0, self.content))


class DeleteOperation(EditOperation):
    """content holds the text being deleted; its length is what gets removed."""

    @property
    def op_type(self):
        return "DELETE"

    def apply(self, text):
        pos = min(self.position_index, len(text))
        return text[:pos] + text[pos + len(self.content):]

    def record(self, inserts, deleted):
        start = self.position_index
        deleted.update(range(start, start + len(self.content)))
