from datetime import datetime, timedelta
from itertools import permutations

from dao.analytics import get_operation_count_by_type, get_stale_sessions
from dao.merge import merge_concurrent
from entity.edit_operation import DeleteOperation, InsertOperation
from entity.session import Session

operations = [
    InsertOperation(session_id=1, position_index=0, content="X"),
    InsertOperation(session_id=2, position_index=5, content="!"),
    DeleteOperation(session_id=3, position_index=0, content="H"),
]

results = {merge_concurrent("HELLO", order) for order in permutations(operations)}
print("Merged in every order:", results)
print("Count by type:", get_operation_count_by_type(operations))

now = datetime.now()
sessions = [Session(session_id=age, last_seen_at=now - timedelta(seconds=age))
            for age in (119, 120, 121)]
print("Stale:", [s.session_id for s in get_stale_sessions(sessions, now)])
