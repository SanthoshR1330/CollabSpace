"""Two users edit the same text at the same time. You type both edits."""
from datetime import timedelta

from dao.collab_space_service_impl import CollabSpaceServiceImpl
from entity.edit_operation import DeleteOperation, InsertOperation
from exception.errors import (DocumentNotFoundError, SectionLockedError,
                              SessionExpiredError)

DOC = 1


def read_number(prompt, low, high):
    while True:
        answer = input(prompt).strip()
        if answer.isdigit() and low <= int(answer) <= high:
            return int(answer)
        print(f"Type a number from {low} to {high}.")


def read_edit(name, text):
    print(f"\n{name}'s edit")
    action = ""
    while action not in ("i", "d"):
        action = input("  i = insert, d = delete: ").strip().lower()
    if action == "i":
        position = read_number(f"  Position (0 to {len(text)}): ", 0, len(text))
        return InsertOperation(position_index=position, content=input("  Text to insert: ")[:500])
    position = read_number(f"  Position (0 to {len(text) - 1}): ", 0, len(text) - 1)
    count = read_number("  How many characters: ", 1, len(text) - position)
    return DeleteOperation(position_index=position, content=text[position:position + count])


service = CollabSpaceServiceImpl()
service.texts[DOC] = "HELLO"
a = service.open_session(DOC, service.user_ids[0])
b = service.open_session(DOC, service.user_ids[1])
try:
    print("In document 1 now: user", a.user_id, "and user", b.user_id)
    text = service.get_document_snapshot(DOC)
    version = service.version(DOC)
    print("Both users see:", text)
    edit_a = read_edit("User A", text)
    edit_b = read_edit("User B", text)
    edits = [service.submit_operation(a.session_id, edit_a),
             service.submit_operation(b.session_id, edit_b)]
    print("\nMerged result:", service.merge_batch(DOC, edits, [version, version]))
    service.take_snapshot(DOC)
    print("Saved to SQL Server.")

    input("\nPress Enter to test a section lock...")
    service.lock_section(DOC, 0, 2, a.session_id)
    try:
        service.submit_operation(b.session_id, InsertOperation(position_index=1, content="?"))
    except SectionLockedError as error:
        print("User B blocked:", error)

    input("Press Enter to test the errors...")
    try:
        service.get_document_snapshot(99)
    except DocumentNotFoundError as error:
        print("DocumentNotFoundError:", error)
    b.last_seen_at -= timedelta(minutes=3)   # pretend User B lost connection
    try:
        service.submit_operation(b.session_id, InsertOperation(position_index=0, content="?"))
    except SessionExpiredError as error:
        print("SessionExpiredError:", error)
finally:
    for session in (a, b):
        if session.status == "Active":
            service.close_session(session.session_id)
