"""Generator sums that record or consume data supplied by the caller."""


def quoted_rent(days, first, rise):
    return sum(first + day * rise for day in range(days))


def record(ledger, charge):
    ledger.append(charge)
    return charge


def invoiced_rent(days, first, rise, ledger):
    return sum(record(ledger, first + day * rise) for day in range(days))


def accepted_orders(n, fee, approvals):
    return sum(fee for order in range(n) if approvals.pop(0))


def shipping_cost(n, price, coupons):
    return sum(price - coupons.pop() if i % 3 == 0 else price for i in range(n))


def full_boxes(n, batches, capacity):
    return sum(batches.pop() // capacity for i in range(n))


def next_shift(hours, rate, premium):
    return sum(rate + premium * i for i in range(hours.pop()))


def account_balance(n, payments, opening):
    return sum((payments.pop() for i in range(n)), opening.pop())


def cases():
    # The rent ledger records every charge, including zero charges.
    for days, first, rise in ((0, 40, 2), (1, 0, 0), (9, 35, -2), (215, 7, 1)):
        yield quoted_rent, (days, first, rise), {}
        yield invoiced_rent, (days, first, rise), {"ledger": [12, 18]}

    # Rejected orders still consume entries. Stop before the spare approvals.
    yield accepted_orders, (4, 75, [False, False, False, False, True]), {}
    yield accepted_orders, (3, 0, [True, False, True, False]), {}
    yield accepted_orders, (5, 14, [True, False, True]), {}

    # Only the discounted orders draw a coupon. A malformed coupon has
    # already left the pile when subtraction fails.
    yield shipping_cost, (7, 16, [1, 4, 2, 0]), {}
    yield shipping_cost, (3, 9), {"coupons": [5, 1]}
    yield shipping_cost, (8, 20, [5, "expired", 2]), {}

    # A value leaves the list before any error in its division.
    yield full_boxes, (2, [25, 9, 13], 4), {}
    yield full_boxes, (1, [25, 9, 13], 0), {}
    yield full_boxes, (0, [25, 9, 13], 0), {}

    # The outer range and the initial balance are evaluated even when
    # no term is produced. A bad shift length is consumed before rejection.
    yield next_shift, ([5, 0], 18, 2), {}
    yield next_shift, ([8, 7], 22, 1), {}
    yield next_shift, ([8, "7"], 22, 1), {}
    yield account_balance, (0, [7, 11], [160, 200]), {}
    yield account_balance, (2, [5, 7, 11]), {"opening": [80]}
    yield account_balance, (2, [5, 7, 11], []), {}

    # A combined stack holds the opening amount on top of the payments.
    stack = [25, 12, 8, 100]
    yield account_balance, (2, stack, stack), {}
