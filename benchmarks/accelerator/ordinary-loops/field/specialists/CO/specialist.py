"""Count house lots without constructing a range for the park rows.

A diagonal ends at the row with its own number. If the first park fits,
each complete spacing in the remaining distance gives one more park.
The first park can lie past the end, including on an empty plan.
"""


def total(side, diagonal, first_park, spacing):
    lots = side * (side + 1) // 2
    if spacing <= 0:
        # Keep Python's descending range semantics and zero-step error.
        return lots - len(range(first_park, diagonal + 1, spacing))
    if first_park > diagonal:
        return lots
    return lots - 1 - (diagonal - first_park) // spacing
