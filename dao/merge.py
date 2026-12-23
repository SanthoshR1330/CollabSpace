def merge_concurrent(base_text, operations):
    """Merge edits that were all made against the same base_text.

    The result does not depend on the order in which the edits arrive.
    Inserts at the same position are ordered by session_id, then content.
    """
    inserts, deleted = [], set()
    for op in operations:
        op.record(inserts, deleted)

    added = {}
    for position, _, content in sorted(inserts):
        position = min(position, len(base_text))
        added[position] = added.get(position, "") + content

    result = []
    for i in range(len(base_text) + 1):
        result.append(added.get(i, ""))
        if i < len(base_text) and i not in deleted:
            result.append(base_text[i])
    return "".join(result)
