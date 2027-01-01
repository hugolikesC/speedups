"""Check when a digit charge may treat a name as a fixed input.

Equal values for base and rate do not link their names. Assigning to
rate inside the loop replaces the argument with the current label,
quotient or remainder. Assigning the remainder to the accumulator
discards the running total. A local named divmod hides the builtin
even before its first assignment, but an empty loop never calls it.
"""


def weighted(n, base, rate):
    cost = 3
    for label in range(n):
        cursor = label
        while cursor:
            cursor, digit = divmod(cursor, base)
            cost += rate * digit + base
    return cost


def base_price(n, base):
    cost = 0
    for cursor in range(n):
        while cursor:
            digit = cursor % base
            cost += base - digit
            cursor //= base
    return cost


def label_rate(n, base, rate):
    cost = 3
    for rate in range(n):
        cursor = rate
        while cursor:
            cursor, digit = divmod(cursor, base)
            cost += rate * digit + base
    return cost


def quotient_rate(n, base, rate):
    cost = 3
    for label in range(n):
        rate = label
        while rate:
            rate, digit = divmod(rate, base)
            cost += rate * digit + base
    return cost


def digit_rate(n, base, rate):
    cost = 3
    for cursor in range(n):
        while cursor:
            cursor, rate = divmod(cursor, base)
            cost += rate * rate + base
    return cost


def overwritten_cost(n, base):
    cost = 3
    for cursor in range(n):
        while cursor:
            cursor, cost = divmod(cursor, base)
            cost += 2 * cost
    return cost


def growing_base(n):
    cost = 2
    for cursor in range(n):
        while cursor:
            digit = cursor % cost
            cost += digit
            cursor //= cost
    return cost


def separate_names(n, base, divisor):
    cost = 0
    for cursor in range(n):
        while cursor:
            digit = cursor % base
            cost += base - digit
            cursor //= divisor
    return cost


def hidden_builtin(n, base):
    cost = 0
    for cursor in range(n):
        while cursor:
            cursor, divmod = divmod(cursor, base)
            cost += divmod
    return cost


def cases():
    calls = []
    for fn in (weighted, label_rate, quotient_rate, digit_rate):
        calls.append((fn, (621, 10, 10), {}))
        calls.append((fn, (24, 10), {"rate": -3}))
    calls.extend([
        (weighted, (621, 10), {"rate": -3}),
        (base_price, (610, 8), {}),
        (separate_names, (610, 8, 8), {}),
        (separate_names, (610, 8, 7), {}),
        (overwritten_cost, (581, 10), {}),
        (growing_base, (530,), {}),
        (hidden_builtin, (1, 10), {}),
        (hidden_builtin, (520, 10), {}),
    ])
    return calls
