-- Each constraint: one valid row (accepted) and one invalid row (rejected).
-- Everything is rolled back, so no data is changed.
USE CollabSpaceDB;
SET NOCOUNT ON;
DECLARE @user INT = (SELECT MIN(UserID) FROM [User]);
DECLARE @doc INT = (SELECT MIN(DocumentID) FROM [Document]);
DECLARE @session INT = (SELECT MIN(SessionID) FROM [Session]);
DECLARE @tests TABLE (id INT IDENTITY, name NVARCHAR(60), expected NVARCHAR(10), command NVARCHAR(500));

INSERT INTO @tests(name, expected, command) VALUES
('Unique email: new', 'Accepted', 'INSERT INTO [User](FirstName,LastName,Email) VALUES (''A'',''B'',''new@test.com'')'),
('Unique email: duplicate', 'Rejected', 'INSERT INTO [User](FirstName,LastName,Email) SELECT TOP 1 ''A'',''B'',Email FROM [User]'),
('Document owner: exists', 'Accepted', CONCAT('INSERT INTO [Document](Title,OwnerID) VALUES (''T'',', @user, ')')),
('Document owner: missing', 'Rejected', 'INSERT INTO [Document](Title,OwnerID) VALUES (''T'',-1)'),
('Session keys and default status', 'Accepted', CONCAT('INSERT INTO [Session](DocumentID,UserID) VALUES (', @doc, ',', @user, ')')),
('Session document: missing', 'Rejected', CONCAT('INSERT INTO [Session](DocumentID,UserID) VALUES (-1,', @user, ')')),
('Session user: missing', 'Rejected', CONCAT('INSERT INTO [Session](DocumentID,UserID) VALUES (', @doc, ',-1)')),
('Session status: invalid', 'Rejected', CONCAT('INSERT INTO [Session](DocumentID,UserID,Status) VALUES (', @doc, ',', @user, ',''Sleeping'')')),
('Edit: valid', 'Accepted', CONCAT('INSERT INTO EditOperation(DocumentID,SessionID,OpType,PositionIndex,Content) VALUES (', @doc, ',', @session, ',''INSERT'',0,''a'')')),
('Edit type: invalid', 'Rejected', CONCAT('INSERT INTO EditOperation(DocumentID,SessionID,OpType,PositionIndex,Content) VALUES (', @doc, ',', @session, ',''MOVE'',0,''a'')')),
('Edit position: negative', 'Rejected', CONCAT('INSERT INTO EditOperation(DocumentID,SessionID,OpType,PositionIndex,Content) VALUES (', @doc, ',', @session, ',''INSERT'',-1,''a'')')),
('Edit document: missing', 'Rejected', CONCAT('INSERT INTO EditOperation(DocumentID,SessionID,OpType,PositionIndex,Content) VALUES (-1,', @session, ',''INSERT'',0,''a'')')),
('Edit session: missing', 'Rejected', CONCAT('INSERT INTO EditOperation(DocumentID,SessionID,OpType,PositionIndex,Content) VALUES (', @doc, ',-1,''INSERT'',0,''a'')')),
('Snapshot document: exists', 'Accepted', CONCAT('INSERT INTO DocumentSnapshot(DocumentID,SnapshotContent) VALUES (', @doc, ',''x'')')),
('Snapshot document: missing', 'Rejected', 'INSERT INTO DocumentSnapshot(DocumentID,SnapshotContent) VALUES (-1,''x'')');

DECLARE @results TABLE (name NVARCHAR(60), expected NVARCHAR(10), actual NVARCHAR(10));
DECLARE @i INT = 1, @name NVARCHAR(60), @expected NVARCHAR(10), @command NVARCHAR(500), @actual NVARCHAR(10);
WHILE @i <= (SELECT COUNT(*) FROM @tests)
BEGIN
    SELECT @name = name, @expected = expected, @command = command FROM @tests WHERE id = @i;
    BEGIN TRY
        BEGIN TRANSACTION;
        EXEC (@command);
        SET @actual = 'Accepted';
        ROLLBACK;
    END TRY
    BEGIN CATCH
        SET @actual = 'Rejected';
        IF @@TRANCOUNT > 0 ROLLBACK;
    END CATCH;
    INSERT INTO @results VALUES (@name, @expected, @actual);
    SET @i += 1;
END;

SELECT name, expected, actual, IIF(expected = actual, 'PASS', 'FAIL') AS result FROM @results;
