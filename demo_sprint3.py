from dao.collab_space_service import ICollabSpaceService
from exception.errors import DocumentNotFoundError, SessionExpiredError

print("Service methods:", len(ICollabSpaceService.__abstractmethods__))

for error in (DocumentNotFoundError(99), SessionExpiredError(5)):
    try:
        raise error
    except (DocumentNotFoundError, SessionExpiredError) as caught:
        print(type(caught).__name__, "-", caught)
