from dao.memory_service import InMemoryCollabSpaceService
from dao.pipeline import Pipeline

service = InMemoryCollabSpaceService({i: "Hello" for i in range(1, 11)})
pipeline = Pipeline(service, editors=30)
pipeline.run(seconds=5)

print("Documents:", len(service.texts), "| Editors:", len(pipeline.sessions))
print("Operations merged:", pipeline.merged)
print("Per second:", pipeline.merged // 5)
print(f"Max latency: {max(pipeline.latencies) * 1000:.1f} ms")
print("Editors in document 1:", pipeline.presence()[1])
