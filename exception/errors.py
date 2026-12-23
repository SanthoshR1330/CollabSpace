class DocumentNotFoundError(Exception):
    def __init__(self, document_id):
        super().__init__(f"Document {document_id} does not exist")


class SessionExpiredError(Exception):
    def __init__(self, session_id):
        super().__init__(f"Session {session_id} has expired")


class SectionLockedError(Exception):
    def __init__(self, document_id):
        super().__init__(f"That section of document {document_id} is locked")
