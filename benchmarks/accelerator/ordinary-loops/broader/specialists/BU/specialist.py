"""Sum reachable warehouse stock by distance from the cart's home row.

A single slice covers all rows where even the farther wall is in range.
Outside that band, two rows equally far from home have the same reachable
columns. Compute those endpoints once for both rows and stop when the cart
cannot reach even its home column.
"""


def total(stock, columns, home_col, home_row, col_spacing, row_spacing, budget):
    rows = len(stock) // columns
    if rows <= 0:
        return 0
    radius = budget // 2
    if (col_spacing <= 0 or row_spacing <= 0 or
            not 0 <= home_col < columns or not 0 <= home_row < rows):
        # Preserve the row calculation for inputs outside the physical model.
        units = 0
        for row in range(rows):
            left_over = radius - row_spacing * abs(home_row - row)
            if left_over >= 0:
                reach = left_over // col_spacing
                start = row * columns + max(home_col - reach, 0)
                stop = row * columns + min(home_col + reach + 1, columns)
                units += sum(stock[start:stop])
        return units
    if radius < 0:
        return 0

    above = home_row
    below = rows - 1 - home_row
    far_row = max(above, below)
    wall_cost = max(home_col, columns - 1 - home_col) * col_spacing
    full = (radius - wall_cost) // row_spacing
    if full >= far_row and len(stock) == rows * columns:
        return sum(stock)

    units = 0
    first = 0
    if full >= 0:
        start = max(0, home_row - full) * columns
        stop = min(rows, home_row + full + 1) * columns
        units = sum(stock[start:stop])
        first = full + 1

    last = min(far_row, radius // row_spacing)
    base = home_row * columns
    for distance in range(first, last + 1):
        reach = (radius - row_spacing * distance) // col_spacing
        left = home_col - reach
        right = home_col + reach + 1
        start = base + (left if left > 0 else 0)
        stop = base + (right if right < columns else columns)
        offset = distance * columns
        if distance <= above:
            units += sum(stock[start - offset:stop - offset])
        if distance and distance <= below:
            units += sum(stock[start + offset:stop + offset])
    return units
