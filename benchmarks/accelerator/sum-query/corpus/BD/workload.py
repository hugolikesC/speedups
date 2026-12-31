"""Raw document bytes for independent reading bundles along two directed links."""


SOURCE = "sum(first[2] + first[3] + second[3] for first in lengths for second in lengths2 if first[1] == second[0])"


def direct(data):
    lengths = data["lengths"]
    lengths2 = data["lengths2"]
    return sum(first[2] + first[3] + second[3] for first in lengths for second in lengths2 if first[1] == second[0])


def specialist(data):
    """Index the smaller binding by the middle document and scan the other."""
    incoming = data["lengths"]
    outgoing = data["lengths2"]
    if not incoming or not outgoing:
        return 0

    groups = {}
    lookup = groups.get
    total = 0
    if len(outgoing) <= len(incoming):
        # Each outgoing link contributes only its final document.
        for middle, _, _, size in outgoing:
            slot = lookup(middle)
            if slot is None:
                groups[middle] = [1, size]
            else:
                slot[0] += 1
                slot[1] += size
        for _, middle, start, via in incoming:
            slot = lookup(middle)
            if slot is not None:
                total += slot[0] * (start + via) + slot[1]
    else:
        # Each incoming link supplies the first two document positions.
        for _, middle, start, via in incoming:
            slot = lookup(middle)
            if slot is None:
                groups[middle] = [1, start + via]
            else:
                slot[0] += 1
                slot[1] += start + via
        for middle, _, _, size in outgoing:
            slot = lookup(middle)
            if slot is not None:
                total += slot[1] + slot[0] * size
    return total
