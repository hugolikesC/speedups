"""Measure mismatched line budgets among paths of equal byte length."""

SOURCE = "sum((left[3] - right[3]) * (left[3] - right[3]) for left in layout for right in layout2 if left[1] == right[1])"


def direct(data):
    layout = data["layout"]
    layout2 = data["layout2"]
    return sum((left[3] - right[3]) * (left[3] - right[3]) for left in layout for right in layout2 if left[1] == right[1])


def specialist(data):
    first = data["layout"]
    second = data["layout2"]
    if not first or not second:
        return 0
    if len(first) > len(second):
        first, second = second, first

    # Per path length, keep the row count and first two sums of powers.
    groups = {}
    lookup = groups.get
    for _, length, _, width in first:
        stats = lookup(length)
        if stats is None:
            groups[length] = [1, width, width * width]
        else:
            stats[0] += 1
            stats[1] += width
            stats[2] += width * width

    if first is second:
        # Every ordered pair in each bucket contributes, including the diagonal.
        return 2 * sum(n * squares - total * total for n, total, squares in groups.values())

    result = 0
    for _, length, _, width in second:
        stats = lookup(length)
        if stats is not None:
            n, total, squares = stats
            result += squares + width * (n * width - 2 * total)
    return result
