class Document:
    def __init__(self, document_id=None, title=None, owner_id=None, created_at=None):
        self.document_id = document_id
        self.title = title
        self.owner_id = owner_id
        self.created_at = created_at

    @property
    def document_id(self):
        return self._document_id

    @document_id.setter
    def document_id(self, value):
        self._document_id = value

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        if value is not None and not 0 < len(value) <= 150:
            raise ValueError("title must be 1 to 150 characters")
        self._title = value

    @property
    def owner_id(self):
        return self._owner_id

    @owner_id.setter
    def owner_id(self, value):
        self._owner_id = value

    @property
    def created_at(self):
        return self._created_at

    @created_at.setter
    def created_at(self, value):
        self._created_at = value

    def __repr__(self):
        return f"Document({vars(self)})"
