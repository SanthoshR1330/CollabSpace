USE CollabSpaceDB;

WITH n AS (SELECT TOP 10 ROW_NUMBER() OVER (ORDER BY (SELECT 1)) i FROM sys.all_objects)
INSERT INTO [User](FirstName, LastName, Email)
SELECT CONCAT('User',i), 'Test', CONCAT('user',i,'@test.com') FROM n;

INSERT INTO [Document](Title, OwnerID)
SELECT CONCAT('Doc ',UserID), UserID FROM [User];

INSERT INTO [Session](DocumentID, UserID)
SELECT DocumentID, OwnerID FROM [Document];

INSERT INTO DocumentSnapshot(DocumentID, SnapshotContent)
SELECT DocumentID, 'Hello' FROM [Document];

WITH n AS (SELECT TOP 20 ROW_NUMBER() OVER (ORDER BY (SELECT 1)) i FROM sys.all_objects)
INSERT INTO EditOperation(DocumentID, SessionID, OpType, PositionIndex, Content)
SELECT s.DocumentID, s.SessionID, 'INSERT', n.i - 1, 'a' FROM [Session] s CROSS JOIN n;
