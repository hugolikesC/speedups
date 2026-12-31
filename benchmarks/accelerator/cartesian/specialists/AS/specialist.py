"""Exact total mass for the fixed BO postcard expression."""


def solve(tables, expr):
    """Use the three positional schemas and fixed formula in README.md."""
    orders, layouts, stocks = tables
    if not orders or not layouts or not stocks:
        return 0

    n = len(orders)
    lots = plates = 0
    for ordered, spare, front, back in orders:
        lots += ordered + spare
        plates += front + back

    # A single stock or layout leaves only one scan after summing orders.
    if len(stocks) == 1:
        basis, coat, trim, tests = stocks[0]
        margin = 2 * trim
        extra = plates * tests
        total = 0
        for w, h, per_lot, fixed in layouts:
            sheets = lots * per_lot + n * fixed + extra
            total += sheets * (w + margin) * (h + margin)
        return total * (basis + coat)

    if len(layouts) == 1:
        w, h, per_lot, fixed = layouts[0]
        planned = lots * per_lot + n * fixed
        total = 0
        for basis, coat, trim, tests in stocks:
            margin = 2 * trim
            sheets = planned + plates * tests
            total += sheets * (w + margin) * (h + margin) * (basis + coat)
        return total

    # Purchased area is w*h + 2*t*(w+h) + 4*t*t.
    area_sum = span_sum = 0
    planned_area = planned_span = planned_count = 0
    for w, h, per_lot, fixed in layouts:
        planned = lots * per_lot + n * fixed
        area = w * h
        span = w + h
        planned_area += area * planned
        planned_span += span * planned
        planned_count += planned
        area_sum += area
        span_sum += span

    # Keep each rate, trim and test allowance from the same stock row.
    m0 = m1 = m2 = d0 = d1 = d2 = 0
    for basis, coat, trim, tests in stocks:
        rate = basis + coat
        linear = rate * trim
        square = linear * trim
        m0 += rate
        m1 += linear
        m2 += square
        d0 += tests * rate
        d1 += tests * linear
        d2 += tests * square

    planned_mass = planned_area * m0 + 2 * planned_span * m1 + 4 * planned_count * m2
    per_plate = area_sum * d0 + 2 * span_sum * d1 + 4 * len(layouts) * d2
    return planned_mass + plates * per_plate
