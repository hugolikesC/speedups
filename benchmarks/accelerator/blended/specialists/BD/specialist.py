"""Sum caption charges by the first episode billed for each extra block."""

from math import isqrt


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, (_, rate, billed), review = expr
    basic = rate[7]
    level = b // d if billed == "y" else billed[6]

    # The preview cannot start before episode index two. A minimum
    # covers both opening episodes. Neither can incur a check fee.
    if n <= 2:
        if n == 2 and billed == "y":
            return basic * (level + (a + b) // d)
        return basic * level * n

    root_sum = -rate[4]
    gap = isqrt(root_sum * root_sum - 4 * rate[5])
    start = (root_sum - gap) // 2
    stop = start + gap + 1
    if n <= start:
        start = stop = 0
    elif n < stop:
        stop = n
    premium = rate[6] - basic
    amount = level * (basic * n + premium * (stop - start))

    # Start at the common billable floor. Every increase above it
    # adds one block on a suffix and the premium on the preview overlap.
    included = -review[5]
    need = (level + 1) * d - b
    last = (n - 1) * a
    # By the final preview at index 16 or earlier, a/d <= 0.3 allows
    # at most five increases. By the eighth the check fee applies and
    # the entire remaining suffix has one price per additional block.
    while need <= last:
        first = (need + a - 1) // a
        price = basic
        if level >= included:
            price += review[6][1]
            if first >= stop:
                # All further blocks have the same price. The shifted
                # line counts only blocks beyond the level already paid.
                if need + d > last:
                    return amount + price * (n - first)
                offset = a * first - need + d
                blocks = total(n - first, a, offset, d, (0, 0, 1, 0, 0, 0, 0, 0, 0, 0))
                return amount + price * blocks

        amount += price * (n - first)
        if first < stop:
            amount += premium * (stop - (first if first > start else start))
        level += 1
        need += d

    return amount
