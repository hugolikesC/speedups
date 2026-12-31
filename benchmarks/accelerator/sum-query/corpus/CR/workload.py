"""Count ordered pairs of incoming links landing in the same directory."""

SOURCE = "sum(left[3] * right[3] for left in traffic for right in traffic2 if left[0] == right[0])"


def direct(data):
    traffic = data["traffic"]
    traffic2 = data["traffic2"]
    return sum(
        left[3] * right[3]
        for left in traffic
        for right in traffic2 if left[0] == right[0]
    )


def specialist(data):
    indexed = data["traffic"]
    other = data["traffic2"]
    if not indexed or not other:
        return 0
    if len(indexed) > len(other):
        indexed, other = other, indexed

    incoming = {}
    lookup = incoming.get
    for directory, _, _, count in indexed:
        incoming[directory] = lookup(directory, 0) + count

    if indexed is other:
        return sum(total * total for total in incoming.values())

    pairs = 0
    for directory, _, _, count in other:
        pairs += count * lookup(directory, 0)
    return pairs
