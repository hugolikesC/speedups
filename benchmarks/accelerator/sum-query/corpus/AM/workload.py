"""Squared differences in maximum line length within each directory depth."""

SOURCE = "sum((document[3] - peer[3]) * (document[3] - peer[3]) for document in layout for peer in layout2 if document[2] == peer[2])"


def direct(data):
    layout = data["layout"]
    layout2 = data["layout2"]
    return sum((document[3] - peer[3]) * (document[3] - peer[3])
               for document in layout for peer in layout2 if document[2] == peer[2])


def specialist(data):
    left = data["layout"]
    right = data["layout2"]
    if not left or not right:
        return 0
    if len(left) > len(right):
        left, right = right, left

    # Swapping the inputs preserves every squared difference. Keep one
    # count, sum and sum of squares per depth on the shorter side.
    moments = {}
    lookup = moments.get
    for _, _, depth, width in left:
        group = lookup(depth)
        if group is None:
            moments[depth] = [1, width, width * width]
        else:
            group[0] += 1
            group[1] += width
            group[2] += width * width

    if left is right:
        # This identity requires the same rows with the same multiplicities.
        return 2 * sum(n * squares - total * total for n, total, squares in moments.values())

    answer = 0
    for _, _, depth, width in right:
        group = lookup(depth)
        if group is not None:
            n, total, squares = group
            answer += squares + width * (n * width - 2 * total)
    return answer
