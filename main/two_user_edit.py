from entity.edit_operation import DeleteOperation, InsertOperation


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
        if action == "d" and not text:
            print("  Nothing to delete.")
            action = ""
    if action == "i":
        number = read_number(f"  Insert before which number (1 to {len(text) + 1}, "
                             f"{len(text) + 1} = at the end): ", 1, len(text) + 1)
        content = input("  Text to insert: ")[:500]
        return InsertOperation(position_index=number - 1, content=content)
    number = read_number(f"  Delete from which number (1 to {len(text)}): ", 1, len(text))
    count = read_number("  How many characters: ", 1, len(text) - number + 1)
    start = number - 1
    return DeleteOperation(position_index=start, content=text[start:start + count])


def show_numbered(text):
    """Print each character with its number underneath, 20 per row."""
    for start in range(0, len(text), 20):
        row = text[start:start + 20]
        print("\n  " + "".join(f"{'_' if c == ' ' else c:>3}" for c in row))
        print("  " + "".join(f"{start + i + 1:>3}" for i in range(len(row))))
    print("  (_ means a space)")


def choose_document(service):
    """Show every hand-editable document with its content, then ask for an ID."""
    print("\nDocuments:")
    for document_id, title in sorted(service.manual_documents.items()):
        print(f"  {document_id}. {title}: {service.get_document_snapshot(document_id)[:80]}")
    while True:
        answer = input("Document ID: ").strip()
        if answer.isdigit() and int(answer) in service.manual_documents:
            return int(answer)
        print("Choose an ID from the list.")


def edit_document(service):
    """1 to 30 users edit the same document by hand."""
    document_id = choose_document(service)
    count = read_number("How many users (1 to 30): ", 1, 30)
    text = service.get_document_snapshot(document_id)
    version = service.version(document_id)
    print(f"Current text: {text}")
    show_numbered(text)
    edits = [read_edit(f"User {n}", text) for n in range(1, count + 1)]

    # Sessions open after typing, so slow typing cannot expire them
    # With more users than the database has, user IDs are reused
    users = service.user_ids
    sessions = [service.open_session(document_id, users[i % len(users)])
                for i in range(count)]
    try:
        edits = [service.submit_operation(s.session_id, e) for s, e in zip(sessions, edits)]
        print("\nResult:", service.merge_batch(document_id, edits, [version] * count))
        print("Saved snapshot", service.take_snapshot(document_id).snapshot_id)
    finally:
        for session in sessions:
            service.close_session(session.session_id)
