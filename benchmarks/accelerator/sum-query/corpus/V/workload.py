"""Within-directory variation in incoming link counts."""


SOURCE = "sum((page[3] - peer[3]) * (page[3] - peer[3]) for page in traffic for peer in traffic2 if page[0] == peer[0])"


def direct(data):
    traffic = data["traffic"]
    traffic2 = data["traffic2"]
    return sum(
        (page[3] - peer[3]) * (page[3] - peer[3])
        for page in traffic for peer in traffic2 if page[0] == peer[0]
    )


def specialist(data):
    left = data["traffic"]
    right = data["traffic2"]
    if not left or not right:
        return 0
    if len(left) > len(right):
        left, right = right, left

    moments = {}
    lookup = moments.get
    for directory, _, _, links in left:
        stats = lookup(directory)
        if stats is None:
            moments[directory] = [1, links, links * links]
        else:
            stats[0] += 1
            stats[1] += links
            stats[2] += links * links

    if left is right:
        return 2 * sum(n * squares - total * total
                       for n, total, squares in moments.values())

    answer = 0
    for directory, _, _, links in right:
        stats = lookup(directory)
        if stats is not None:
            n, total, squares = stats
            answer += squares + links * (n * links - 2 * total)
    return answer
