"""Line-count dispersion among pairs of documents with equal heading counts."""

SOURCE = "sum((page[3] - peer[3]) * (page[3] - peer[3]) for page in sections for peer in sections2 if page[2] == peer[2])"


def direct(data):
    sections = data["sections"]
    sections2 = data["sections2"]
    return sum(
        (page[3] - peer[3]) * (page[3] - peer[3])
        for page in sections
        for peer in sections2 if page[2] == peer[2]
    )


def specialist(data):
    """Sum the same ordered pairs using three integers per heading count."""
    left, right = data["sections"], data["sections2"]
    if not left or not right:
        return 0
    if len(left) > len(right):
        left, right = right, left

    groups = {}
    lookup = groups.get
    for _, _, headings, lines in left:
        stats = lookup(headings)
        if stats is None:
            groups[headings] = [1, lines, lines * lines]
        else:
            stats[0] += 1
            stats[1] += lines
            stats[2] += lines * lines

    total = 0
    if left is right or left == right:
        # Both orientations count. Each diagonal pair contributes zero.
        for count, linear, square in groups.values():
            total += count * square - linear * linear
        return 2 * total

    for _, _, headings, lines in right:
        stats = lookup(headings)
        if stats is not None:
            count, linear, square = stats
            total += (count * lines - 2 * linear) * lines + square
    return total
