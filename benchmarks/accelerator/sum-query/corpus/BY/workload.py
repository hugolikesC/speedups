"""Measure differences in the lengths of pages linking to a common target."""


SOURCE = "sum((first[2] - second[2]) * (first[2] - second[2]) for first in lengths for second in lengths2 if first[1] == second[1])"


def direct(data):
    lengths = data["lengths"]
    lengths2 = data["lengths2"]
    return sum(
        (first[2] - second[2]) * (first[2] - second[2])
        for first in lengths
        for second in lengths2 if first[1] == second[1]
    )


def specialist(data):
    left = data["lengths"]
    right = data["lengths2"]
    if not left or not right:
        return 0
    # A squared gap is symmetric, so index the smaller collection.
    if len(left) > len(right):
        left, right = right, left
    groups = {}
    lookup = groups.get
    for _, target, size, _ in left:
        stats = lookup(target)
        if stats is None:
            groups[target] = [1, size, size * size]
        else:
            stats[0] += 1
            stats[1] += size
            stats[2] += size * size

    total = 0
    if left is right:
        # Each distinct position pair occurs in both orders.
        for count, length_sum, square_sum in groups.values():
            if count > 1:
                total += count * square_sum - length_sum * length_sum
        return 2 * total

    for _, target, size, _ in right:
        stats = lookup(target)
        if stats is not None:
            count, length_sum, square_sum = stats
            total += (count * size - 2 * length_sum) * size + square_sum
    return total
