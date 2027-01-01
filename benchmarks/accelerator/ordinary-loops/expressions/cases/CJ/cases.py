"""Range totals with nested generators, shadowed names and live state."""


def sample_positions(count, pitch, origin=0):
    return sum(origin + index * pitch for index in range(count))


def ticket_numbers(first, stop, step):
    return sum(range(first, stop, step))


def daily_balance(days, opening):
    return sum(range(days), opening)


def queue_waits(groups):
    # A group of size k waits a total of 0 + ... + (k - 1) turns.
    return sum(sum(range(size)) for size in range(1, groups + 1))


def row_scores(rows):
    # The inner range reads the outer row. Its target hides that row
    # only inside the inner generator, including on an empty first row.
    return sum(sum(row for row in range(row)) + row for row in range(rows))


def section_labels(section):
    # The first iterable is evaluated before the target gets its value.
    return sum(section + 1 for section in range(section))


def cell_labels(rows, width):
    # The second iterable instead reads a local name before assignment.
    return sum(row + width for row in range(rows) for width in range(width))


def subtotal(count, sum):
    # A caller's numeric subtotal hides the built-in even for zero items.
    return sum(item for item in range(count))


def balances(days, balance):
    return sum((balance := balance + day) for day in range(days))


def completed_rows(rows, cursor):
    # The caller can observe the position of the last row visited.
    return sum(sum(range(cursor[0])) for cursor[0] in range(rows))


def unit_budgets(first, stop, cursor):
    # Split a budget among all pairs in each successively smaller group.
    # A singleton fails after the cursor has already been updated.
    return sum(
        120 // sum(range(cursor[0])) for cursor[0] in range(first, stop, -1)
    )


def shares(groups, members, divisor):
    return sum(
        sum((group + member) // divisor for member in range(members))
        for group in range(groups)
    )


def cases():
    yield sample_positions, (19, 3), {}
    yield sample_positions, (7, -5), {"origin": 20}
    yield sample_positions, (0, 9), {}
    yield ticket_numbers, (4, 29, 3), {}
    yield ticket_numbers, (16, -6, -4), {}
    yield ticket_numbers, (8, 8, 0), {}
    yield ticket_numbers, (2, 12, 1.0), {}
    yield daily_balance, (5, -12), {}
    yield daily_balance, (0, 2.5), {}
    yield queue_waits, (11,), {}
    yield queue_waits, (0,), {}
    yield row_scores, (9,), {}
    yield row_scores, (1,), {}
    yield section_labels, (14,), {}
    yield section_labels, (), {"section": -2}
    yield cell_labels, (0, 5), {}
    yield cell_labels, (3, 5), {}
    yield subtotal, (4,), {"sum": 8}
    yield subtotal, (0, 0), {}
    yield balances, (6, -3), {}
    yield balances, (1, 12), {}
    yield completed_rows, (0, [17]), {}
    yield completed_rows, (7, [17]), {}
    yield completed_rows, (3, []), {}
    yield unit_budgets, (5, 1, [0]), {}
    yield unit_budgets, (5, 0, [0]), {}
    yield shares, (4, 6, 3), {}
    yield shares, (0, 3, 0), {}
    yield shares, (4, 0, 0), {}
    yield shares, (4, 3, 0), {}
