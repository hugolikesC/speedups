"""Heading-weighted length differences for side-by-side document review."""

SOURCE = "sum((2 + left[2] + right[2]) * (left[3] - right[3]) * (left[3] - right[3]) for left in sections for right in sections2)"


def direct(data):
    sections = data["sections"]
    sections2 = data["sections2"]
    return sum(
        (2 + left[2] + right[2]) * (left[3] - right[3]) * (left[3] - right[3])
        for left in sections
        for right in sections2
    )


def _moments(rows):
    lines = squares = headings = heading_lines = heading_squares = 0
    for _, _, h, length in rows:
        square = length * length
        lines += length
        squares += square
        headings += h
        heading_lines += h * length
        heading_squares += h * square
    # The start of each file is another review point alongside its headings.
    n = len(rows)
    return n, lines, squares, n + headings, lines + heading_lines, squares + heading_squares


def specialist(data):
    first = data["sections"]
    second = data["sections2"]
    if not first or not second:
        return 0

    a = _moments(first)
    b = a if second is first else _moments(second)
    # Indices 0..2 hold ordinary moments, 3..5 weight each row by 1 + headings.
    from_left = a[5] * b[0] - 2 * a[4] * b[1] + a[3] * b[2]
    from_right = b[5] * a[0] - 2 * b[4] * a[1] + b[3] * a[2]
    return from_left + from_right
