class DocumentSnapshot:
    def __init__(self, snapshot_id=None, document_id=None, snapshot_content="", taken_at=None):
        self.snapshot_id = snapshot_id
        self.document_id = document_id
        self.snapshot_content = snapshot_content
        self.taken_at = taken_at

    @property
    def snapshot_id(self):
        return self._snapshot_id

    @snapshot_id.setter
    def snapshot_id(self, value):
        self._snapshot_id = value

    @property
    def document_id(self):
        return self._document_id

    @document_id.setter
    def document_id(self, value):
        self._document_id = value

    @property
    def snapshot_content(self):
        return self._snapshot_content

    @snapshot_content.setter
    def snapshot_content(self, value):
        self._snapshot_content = value

    @property
    def taken_at(self):
        return self._taken_at

    @taken_at.setter
    def taken_at(self, value):
        self._taken_at = value

    def __repr__(self):
        return f"DocumentSnapshot({vars(self)})"
