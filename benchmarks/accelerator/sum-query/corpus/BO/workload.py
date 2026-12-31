"""Extra outgoing-link checks when one edit invalidates a whole directory."""


SOURCE = "sum(page[2] * (folder[1] - 1) for folder in folders for page in traffic if page[0] == folder[0])"


def direct(data):
    folders = data["folders"]
    traffic = data["traffic"]
    return sum(page[2] * (folder[1] - 1)
               for folder in folders for page in traffic if page[0] == folder[0])


def specialist(data):
    """Group the shorter input by directory and probe once per other row."""
    folders = data["folders"]
    traffic = data["traffic"]
    if not folders or not traffic:
        return 0

    weights = {}
    get = weights.get
    total = 0
    if len(folders) <= len(traffic):
        for directory, size, _, _ in folders:
            # Subtract once for each folder row, even for a repeated ID.
            weights[directory] = get(directory, 0) + size - 1
        for directory, _, outgoing, _ in traffic:
            total += outgoing * get(directory, 0)
    else:
        for directory, _, outgoing, _ in traffic:
            weights[directory] = get(directory, 0) + outgoing
        for directory, size, _, _ in folders:
            total += (size - 1) * get(directory, 0)
    return total
