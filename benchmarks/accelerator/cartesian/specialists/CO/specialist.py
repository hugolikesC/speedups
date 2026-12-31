"""Exact staffing-error sum for the three-course menu expression."""


def solve(tables, expr):
    if not all(tables):
        return 0

    # Literal positions in the fixed menu expression. Both squares are
    # products of identical operands, so read the first copy of each.
    prep_budget = expr[1][1][2]
    late = expr[2][1]
    guests = late[1]
    finish_budget = late[2][2]
    g2 = guests * guests

    # One empty menu starts with both allowances still to spend.
    count = 1
    prep = -prep_budget
    finish = -finish_budget
    score = prep * prep + g2 * finish * finish
    for rows in tables[:3]:
        sx = sy = xx = yy = 0
        for batches, seconds, steps, per_step in rows:
            x = batches * seconds
            y = steps * per_step
            sx += x
            sy += y
            xx += x * x
            yy += y * y

        # Form the cross terms before updating the two residual sums.
        size = len(rows)
        score = (size * score + count * (xx + g2 * yy)
                 + 2 * (prep * sx + g2 * finish * sy))
        prep = size * prep + count * sx
        finish = size * finish + count * sy
        count *= size

    for unused in tables[3:]:
        score *= len(unused)
    return score
