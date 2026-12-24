from datetime import datetime, timedelta
from itertools import permutations
from unittest.mock import MagicMock, patch

import pytest

from dao.analytics import (get_most_active_documents, get_operation_count_by_type,
                           get_sessions_by_status, get_stale_sessions)
from dao.collab_space_service_impl import CollabSpaceServiceImpl
from dao.memory_service import InMemoryCollabSpaceService
from dao.merge import merge_concurrent
from dao.pipeline import Pipeline
from entity.document import Document
from entity.edit_operation import DeleteOperation, EditOperation, InsertOperation
from entity.session import Session
from entity.user import User
from exception.errors import (DocumentNotFoundError, SectionLockedError,
                              SessionExpiredError)
from util.db_connection import DBConnection


def insert(position, content, session_id=1):
    return InsertOperation(session_id=session_id, position_index=position, content=content)


def delete(position, content, session_id=1):
    return DeleteOperation(session_id=session_id, position_index=position, content=content)


@pytest.fixture
def service():
    return InMemoryCollabSpaceService({1: "HELLO"})


def test_tc01_non_overlapping_inserts():
    assert merge_concurrent("HELLO", [insert(0, "X"), insert(5, "!", 2)]) == "XHELLO!"


def test_tc02_insert_and_delete_same_position():
    operations = [insert(0, "J"), delete(0, "H", 2)]
    assert merge_concurrent("HELLO", operations) == "JELLO"


@pytest.mark.parametrize("age, stale", [(119, False), (120, True), (121, True)])
def test_tc03_stale_boundary(age, stale):
    now = datetime.now()
    session = Session(1, last_seen_at=now - timedelta(seconds=age))
    assert bool(get_stale_sessions([session], now)) is stale


def test_tc04_expired_session_rejected(service):
    session = service.open_session(1, 1)
    session.last_seen_at -= timedelta(minutes=3)
    with pytest.raises(SessionExpiredError):
        service.submit_operation(session.session_id, insert(0, "a"))
    assert session.status == "Expired"


def test_tc05_missing_document_type_and_message(service):
    with pytest.raises(DocumentNotFoundError, match="Document 99 does not exist"):
        service.get_document_snapshot(99)


def test_tc06_mixed_operations_apply_polymorphically():
    text = "Hello"
    for operation in [insert(5, "!"), delete(0, "H"), insert(0, "J")]:
        text = operation.apply(text)
    assert text == "Jello!"


def test_tc07_every_arrival_order_converges():
    operations = [insert(0, "X"), insert(0, "Y", 2), delete(1, "EL", 3), delete(2, "LL", 4)]
    results = {merge_concurrent("HELLO", order) for order in permutations(operations)}
    assert results == {"XYHO"}


def test_tc08_stale_sessions_empty():
    assert get_stale_sessions([], datetime.now()) == []


def test_tc08_most_active_documents_with_ties():
    documents = [Document(2, "B"), Document(1, "A"), Document(3, "C")]
    operations = [InsertOperation(document_id=i, content="a") for i in (2, 1, 3, 3)]
    result = get_most_active_documents(documents, operations, 2)
    assert [(a.document_id, a.operation_count) for a in result] == [(3, 2), (1, 1)]


def test_tc08_most_active_documents_empty():
    assert get_most_active_documents([], [], 3) == []


def test_tc09_open_session_with_mocked_database():
    connection = MagicMock()
    cursor = connection.cursor.return_value
    cursor.fetchall.side_effect = [[(1, "HELLO")], [(1,)]]   # documents, users
    cursor.fetchone.return_value = (7, datetime.now())
    with patch.object(DBConnection, "get_connection", return_value=connection), \
         patch.object(CollabSpaceServiceImpl, "_add_manual_documents", return_value={}):
        service = CollabSpaceServiceImpl()
        session = service.open_session(1, 1)
    inserts = [c for c in cursor.execute.call_args_list if "INSERT INTO [Session]" in c.args[0]]
    assert session.session_id == 7
    assert len(inserts) == 1
    connection.commit.assert_called_once()


def test_tc10_latency_under_300_ms():
    service = InMemoryCollabSpaceService({i: "Hello" for i in range(1, 11)})
    pipeline = Pipeline(service, editors=30)
    pipeline.run(seconds=3)
    assert pipeline.latencies
    assert max(pipeline.latencies) < 0.3


def test_valid_document_raises_nothing(service):
    assert service.get_document_snapshot(1) == "HELLO"


def test_open_session_on_missing_document(service):
    with pytest.raises(DocumentNotFoundError):
        service.open_session(99, 1)


def test_active_session_can_submit(service):
    session = service.open_session(1, 1)
    operation = service.submit_operation(session.session_id, insert(0, "a"))
    assert service.merge_operation(1, operation) == "aHELLO"


def test_closed_session_rejected(service):
    session = service.open_session(1, 1)
    service.close_session(session.session_id)
    with pytest.raises(SessionExpiredError):
        service.submit_operation(session.session_id, insert(0, "a"))


def test_lock_blocks_other_user(service):
    owner, other = service.open_session(1, 1), service.open_session(1, 2)
    service.lock_section(1, 0, 2, owner.session_id)
    with pytest.raises(SectionLockedError):
        service.submit_operation(other.session_id, insert(1, "a"))


def test_unlock_allows_other_user(service):
    owner, other = service.open_session(1, 1), service.open_session(1, 2)
    service.lock_section(1, 0, 2, owner.session_id)
    service.unlock_section(1, 0, 2)
    assert service.submit_operation(other.session_id, insert(1, "a"))


def test_restore_snapshot(service):
    snapshot = service.take_snapshot(1)
    service.merge_operation(1, insert(5, "!"))
    assert service.restore_version(1, snapshot.snapshot_id) == "HELLO"


def test_restore_unknown_snapshot(service):
    with pytest.raises(ValueError):
        service.restore_version(1, 999)


def test_old_edit_is_shifted(service):
    version = service.version(1)
    service.merge_batch(1, [insert(0, "X")])
    assert service.merge_batch(1, [insert(5, "!", 2)], [version]) == "XHELLO!"


def test_sessions_filtered_by_status():
    sessions = [Session(1), Session(2, status="Closed")]
    assert [s.session_id for s in get_sessions_by_status(sessions, "Closed")] == [2]


def test_operations_counted_by_type():
    operations = [insert(0, "a"), delete(0, "a"), insert(1, "b")]
    assert get_operation_count_by_type(operations) == {"INSERT": 2, "DELETE": 1}


def test_invalid_email_rejected():
    with pytest.raises(ValueError, match="invalid email"):
        User(email="wrong")


def test_invalid_status_rejected():
    with pytest.raises(ValueError):
        Session(status="Sleeping")


def test_negative_position_rejected():
    with pytest.raises(ValueError):
        insert(-1, "a")


def test_abstract_operation_cannot_be_created():
    with pytest.raises(TypeError):
        EditOperation()


def test_insert_past_end_appends():
    assert insert(100, "!").apply("Hi") == "Hi!"
