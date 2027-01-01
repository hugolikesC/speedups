"""Ruling length for sets of printed tournament score sheets.

The printable area after trim fits at most width team columns and height
round rows. A format uses C = x+1 columns and R = y+1 rows. Centre its grid
and leave room for notes without wasting too much paper. Bound the sum of
the four margins and the difference between horizontal and vertical totals.

Print one complete grid per team for each allowable format. For column
pitch p and row pitch q in mm, a single sheet needs C+1 vertical lines
of length q*R and R+1 horizontal lines of length p*C. The total length in
mm for that format is (p+q)*C²*R + q*C*R + p*C², including outer borders.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    p = rng.randint(9, 14)
    q = rng.randint(7, 12)
    horizontal = p * max(0, width - 1)
    vertical = q * max(0, height - 1)
    span = horizontal + vertical
    gap = horizontal - vertical

    # Set the margin allowances relative to the one-cell layout.
    # Round the lower limit down and the upper limits up to 5 mm.
    least = 5 * (span * rng.randint(17, 23) // 500)
    most = 5 * ((span * rng.randint(58, 68) + 499) // 500)
    imbalance = 5 * ((span * rng.randint(26, 34) + 499) // 500)

    # The actual margins total span - p*x - q*y. The horizontal
    # margins exceed the vertical ones by gap - p*x + q*y.
    rules = ((p, q, span - least), (-p, -q, most - span),
             (-p, q, imbalance - gap), (p, -q, imbalance + gap))
    c = (2 * (p + q), 4 * p + 3 * q, p + 2 * q, 2 * p + q,
         2 * p + 3 * q, 0, 0, p + q, 0, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    (p, q, upper), (_, _, neg_lower), (_, _, left), (_, _, right) = rules
    fixed, col, row, col2, both, _, _, col2row, _, _ = c
    total = 0
    for x in range(width):
        used = p * x
        if used > upper:
            break
        # Intersect both margin bands at this column count.
        first = (max(-neg_lower - used, used - right) + q - 1) // q
        last = min(upper - used, left + used) // q
        if last < 0 or first >= height or first > last:
            continue
        one_round = fixed + x * (col + x * col2)
        per_round = row + x * (both + x * col2row)
        for y in range(height):
            if y > last:
                break
            if y >= first:
                total += one_round + y * per_round
    return total
