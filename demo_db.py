from dao.collab_space_service_impl import CollabSpaceServiceImpl
from dao.pipeline import Pipeline

service = CollabSpaceServiceImpl()
snapshot = service.take_snapshot(1)
pipeline = Pipeline(service, editors=30)
try:
    pipeline.run(seconds=5)
    print("Operations saved:", pipeline.merged)
    print(f"Max latency: {max(pipeline.latencies) * 1000:.1f} ms")
    print("Document 1 now:", service.get_document_snapshot(1)[:60])
    for document_id in service.texts:
        service.take_snapshot(document_id)
    print("Restored:", service.restore_version(1, snapshot.snapshot_id)[:60])
finally:
    for session in pipeline.sessions:
        service.close_session(session.session_id)
