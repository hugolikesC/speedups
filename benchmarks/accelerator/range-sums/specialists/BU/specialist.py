"""Exact walking distance for the widening stadium sections."""


def solve(bounds, expr):
    """Return the combined walk in centimetres for the stadium layout."""
    sections = bounds[0][0]
    if sections == 0:
        return 0
    rows = bounds[1][0]
    front = bounds[2][0]
    row_walk = expr[1]
    section_walk = row_walk[1]
    entrance_cm = section_walk[1]
    section_cm = section_walk[2][1]
    row_cm = row_walk[2][1]
    seat_cm = expr[2][1]

    # Average over sections and over the seats of a single row. Twice
    # that distance is fixed + slope * row_index, with no rounding.
    fixed = 2 * entrance_cm + (sections - 1) * section_cm + (front - 1) * seat_cm
    slope = 2 * row_cm + seat_cm

    # The seat count per section is rows * width / 2. The sum of row
    # indices weighted by their seat counts is rows * moment / 6.
    width = 2 * front + rows - 1
    moment = (rows - 1) * (3 * front + 2 * rows - 1)
    return sections * rows * (3 * width * fixed + moment * slope) // 12
