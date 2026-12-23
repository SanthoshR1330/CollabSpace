class Session:
    def __init__(self, session_id=None, document_id=None, user_id=None, connected_at=None, last_seen_at=None, status="Active"):
        self.session_id = session_id
        self.document_id = document_id
        self.user_id = user_id
        self.connected_at = connected_at
        self.last_seen_at = last_seen_at
        self.status = status

    @property
    def session_id(self):
        return self._session_id

    @session_id.setter
    def session_id(self, value):
        self._session_id = value

    @property
    def document_id(self):
        return self._document_id

    @document_id.setter
    def document_id(self, value):
        self._document_id = value

    @property
    def user_id(self):
        return self._user_id

    @user_id.setter
    def user_id(self, value):
        self._user_id = value

    @property
    def connected_at(self):
        return self._connected_at

    @connected_at.setter
    def connected_at(self, value):
        self._connected_at = value

    @property
    def last_seen_at(self):
        return self._last_seen_at

    @last_seen_at.setter
    def last_seen_at(self, value):
        self._last_seen_at = value

    @property
    def status(self):
        return self._status

    @status.setter
    def status(self, value):
        if value not in ("Active", "Closed", "Expired"):
            raise ValueError("invalid status")
        self._status = value

    def __repr__(self):
        return f"Session({vars(self)})"
