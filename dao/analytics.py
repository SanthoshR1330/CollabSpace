from collections import Counter
from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True)
class DocumentActivity:
    document_id: int
    title: str
    operation_count: int


def get_sessions_by_status(sessions, status):
    return [s for s in sessions if s.status == status]


def get_operation_count_by_type(operations):
    return dict(Counter(op.op_type for op in operations))


def get_stale_sessions(sessions, now, timeout=timedelta(minutes=2)):
    return [s for s in sessions
            if s.status == "Active" and now - s.last_seen_at >= timeout]


def get_most_active_documents(documents, operations, top_n):
    counts = Counter(op.document_id for op in operations)
    activity = [DocumentActivity(d.document_id, d.title, counts[d.document_id])
                for d in documents if counts[d.document_id]]
    activity.sort(key=lambda a: (-a.operation_count, a.document_id))
    return activity[:max(top_n, 0)]
