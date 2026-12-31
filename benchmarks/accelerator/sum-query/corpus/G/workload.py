"""Total squared file size gaps within each direct directory."""

SOURCE = "sum((left[2] - right[2]) * (left[2] - right[2]) for left in pages for right in pages2 if left[1] == right[1])"


def direct(data):
    pages = data["pages"]
    pages2 = data["pages2"]
    return sum((left[2] - right[2]) * (left[2] - right[2]) for left in pages for right in pages2 if left[1] == right[1])


def specialist(data):
    """Sum squared gaps using a directory index over the smaller input."""
    small = data["pages"]
    large = data["pages2"]
    if not small or not large:
        return 0
    if len(small) > len(large):
        small, large = large, small

    groups = {}
    lookup = groups.get
    for _, folder, size, _ in small:
        stats = lookup(folder)
        if stats is None:
            groups[folder] = [1, size, size * size]
        else:
            stats[0] += 1
            stats[1] += size
            stats[2] += size * size

    if small is large:
        # Both orientations of every pair contribute.
        return 2 * sum(n * squares - total * total
                       for n, total, squares in groups.values())

    result = 0
    for _, folder, size, _ in large:
        stats = lookup(folder)
        if stats is not None:
            n, total, squares = stats
            result += (n * size - 2 * total) * size + squares
    return result
