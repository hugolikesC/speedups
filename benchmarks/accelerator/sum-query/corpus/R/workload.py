"""Compare heading and line differences across direct document directories."""

SOURCE = "sum((first[2] - second[2]) * (first[3] - second[3]) for first in sections for second in sections2 if first[1] != second[1])"


def direct(data):
    sections = data["sections"]
    sections2 = data["sections2"]
    return sum(
        (first[2] - second[2]) * (first[3] - second[3])
        for first in sections
        for second in sections2 if first[1] != second[1]
    )


def specialist(data):
    """Sum paired differences using counts and three moments per folder."""
    left = data["sections"]
    right = data["sections2"]
    if not left or not right:
        return 0
    # Swapping the bindings changes both signs, preserving the product.
    if len(left) > len(right):
        left, right = right, left

    folders = {}
    lookup = folders.get
    for _, folder, headings, lines in left:
        group = lookup(folder)
        if group is None:
            folders[folder] = [1, headings, lines, headings * lines]
        else:
            group[0] += 1
            group[1] += headings
            group[2] += lines
            group[3] += headings * lines

    size = len(left)
    total_h = total_l = total_hl = 0
    same = left is right
    within = 0
    for count, h, line_sum, hl in folders.values():
        total_h += h
        total_l += line_sum
        total_hl += hl
        if same:
            within += count * hl - h * line_sum
    if same:
        # Both orders count, and a single row paired with itself contributes zero.
        return 2 * (size * total_hl - total_h * total_l - within)

    answer = 0
    for _, folder, headings, lines in right:
        count, h, line_sum, hl = lookup(folder, (0, 0, 0, 0))
        # Remove this folder from all four sums before applying the row.
        answer += ((size - count) * headings * lines + (total_hl - hl)
                   - headings * (total_l - line_sum) - lines * (total_h - h))
    return answer
