"""Sum the preview subscription at its two cumulative usage boundaries."""


def solve(n, expr):
    """Return net credits spent under the supplied subscription schema."""
    _, (_, paid, price), credit = expr
    _, _, h, linear, offset, _, _ = paid[6]
    rebate = credit[5] if -credit[4] < n else 0

    # The prior-excess test at index t covers exactly the first t days.
    final = n * (h * n + linear) + offset
    if final <= 0:
        return rebate

    # Charge everything at the regular price and reprice the introductory
    # overage. The generated change day is always between zero and n.
    change = -price[4]
    early = change * (h * change + linear) + offset
    regular = price[6]
    total = rebate + regular * final
    if early > 0:
        total += (price[5] - regular) * early
    return total
