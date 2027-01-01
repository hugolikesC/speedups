"""Two groups of neighbouring totals with short and long comment dividers."""


def cases():
    rows = b"""def row(n):
    total = 0
    for i in range(n):
        total += i + 1
    return total
# Only the odd-numbered rows.
def row_odd(n):
    total = 0
    for i in range(n):
        if i % 2 == 0:
            total += i + 1
    return total

# Fill the remaining rows.
def row_even(n):
    total = 0
    for i in range(n):
        if i % 2:
            total += i + 1
    return total"""

    columns = b'''def col_pair(n):
    """Count both copies of each column."""
    total = 0
    for i in range(n):
        total += 2 * (n - i)
    return total
# Single copies.
def col(n):
    total = 0
    for i in range(n):
        # Each column is one tile shorter than its neighbour.
        total += n - i
    return total

# Include a cap on every column.
def col_cap(n):
    total = 0
    for i in range(n):
        total += (
            n - i
            + 1
        )
    return total'''

    page = rows + b"\n\n# Column totals\n# -------------\n\n" + columns
    flipped = columns + b"\n# Row totals\n" + rows + b"\n"
    row, odd, even, pair, col, cap = (
        i for i, line in enumerate(page.splitlines(), 1) if line.startswith(b"def ")
    )
    last = flipped.splitlines().index(b"def row_even(n):") + 1
    return (
        (page, row, "row"),
        (page, odd, "row_odd"),
        (page, even, "row_even"),
        (page, pair, "col_pair"),
        (page, col, "col"),
        (page, cap, "col_cap"),
        (flipped, 1, "col_pair"),
        (flipped, last, "row_even"),
        # Two comment lines, then two nearby definitions with the wrong name.
        (page, odd - 1, "row_odd"),
        (page, pair - 2, "col_pair"),
        (page, pair, "col"),
        (page, col, "col_cap"),
    )
