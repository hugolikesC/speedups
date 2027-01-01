"""Starting values, argument order and error handling in generator sums."""


def tile_count(n):
    return sum(2 * i + 1 for i in range(n))


def installed_cost(n):
    return sum((2 * i + 1 for i in range(n)), 37)


def balance(n, opening):
    return sum((2 * i + 1 for i in range(n)), start=opening)


def after_credit(n, included, credit):
    return sum((3 * i for i in range(n) if i >= included), -credit)


def booth_fee(rows, columns, setup):
    return sum(
        ((i + 1) * (j + 1) for i in range(rows) for j in range(columns)),
        start=setup,
    )


def shared_setup(n, teams):
    return sum((i + 2 for i in range(n)), start=90 // teams)


def rate_card(n, rates):
    # The rate card lists the setup charge first, then the unit price.
    return sum((rates[0] * (i + 1) for i in range(n)), rates.pop(0))


def debit_setup(n, fees, divisor):
    return sum((i // divisor for i in range(n)), start=fees.pop())


def double_start(n, fees):
    return sum((i + 1 for i in range(n)), fees.pop(0), start=fees.pop(0))


def wrong_keyword(n, divisor):
    return sum((i // divisor for i in range(n)), initial=5)


def surplus_argument(n):
    return sum((2 * i + 1 for i in range(n)), 3, 4)


def cases():
    for n in (0, 1, 13):
        yield tile_count, (n,), {}
        yield installed_cost, (n,), {}
        yield balance, (n,), {"opening": 37}
        yield balance, (n, 0.0), {}
        yield balance, (n, True), {}
        yield balance, (n, None), {}
    yield balance, (0, "pending"), {}
    yield balance, (3, [7]), {}
    yield after_credit, (9, 9, 20), {}
    yield after_credit, (10, 4, 20), {}
    yield booth_fee, (0, 8, 41), {}
    yield booth_fee, (6, 0, 0.5), {}
    yield booth_fee, (8, 11, -17), {}
    yield shared_setup, (7, 3), {}
    yield shared_setup, (0, 0), {}
    yield rate_card, (6, [25, 3]), {}
    yield rate_card, (0, [19]), {}
    # The outer range is constructed before the start is evaluated.
    yield rate_card, (2.5, [12, 4]), {}
    yield debit_setup, (0, [5, 8], 0), {}
    yield debit_setup, (4, [5, 8], 0), {}
    # Bad calls may evaluate their arguments without visiting any item.
    yield double_start, (3, [5, 9, 12]), {}
    yield wrong_keyword, (7, 0), {}
    yield wrong_keyword, (0, 2), {}
    yield surplus_argument, (4,), {}
