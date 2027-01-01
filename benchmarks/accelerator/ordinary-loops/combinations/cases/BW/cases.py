"""Serial label ink totals with reused names and observable printer records."""


def ink(n, first, prices):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number))


def inspection(first, n, rates):
    return sum(rates[int(mark)] for label in range(first, n + first)
               for mark in str(label))


def same_target(n, first, prices):
    # The second iterator consumes the label before its name is rebound.
    return sum(prices[int(label)] for label in range(first, first + n)
               for label in str(label))


def start_as_target(n, first, prices):
    return sum(prices[int(digit)] for first in range(first, first + n)
               for digit in str(first))


def repeat_start(n, first, prices):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(first))


def shadow_table(n, first, prices):
    # The inner target hides the price list even in the subscript expression.
    return sum(prices[int(prices)] for number in range(first, first + n)
               for prices in str(number))


def table_as_label(n, first, prices):
    return sum(prices[int(digit)] for prices in range(first, first + n)
               for digit in str(prices))


def shadow_converter(n, first, prices, int):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number))


def adjust_zero(n, first, prices):
    current = prices
    current[0] += 2
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number))


def record_batch(n, first, prices):
    cost = sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number))
    prices.append(cost)
    return cost


def record_digits(n, first, prices, seen):
    # Record each attempt, including a digit whose price lookup will fail.
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number) if seen.append(digit) is None)


def cases():
    prices = [4, 1, 6, 8, 5, 7, 9, 2, 10, 3]
    return (
        (ink, (417, 0, prices[:]), {}),
        (ink, (1, 0, prices[:]), {}),
        (ink, (0, 9, None), {}),
        (ink, (391, -1, prices[:]), {}),
        (ink, (400, 0, prices[:9]), {}),
        (ink, (8, 8, [1.5] * 10), {}),
        (inspection, (987,), {"n": 402, "rates": prices[:]}),
        (inspection, (98, 4, tuple(prices)), {}),
        (same_target, (425, 87, prices[:]), {}),
        (start_as_target, (397, 991, prices[:]), {}),
        (repeat_start, (410, 99, prices[:]), {}),
        (shadow_table, (401, 1, prices[:]), {}),
        (shadow_table, (1, 0, prices[:]), {}),
        (shadow_converter, (399, 97, prices[:]), {"int": 2}),
        (adjust_zero, (401, 97, prices[:]), {}),
        (adjust_zero, (0, 1, prices[:]), {}),
        (adjust_zero, (6, -2, prices[:]), {}),
        (record_batch, (390, 994, prices[:]), {}),
        (record_batch, (3, 8, prices[:9]), {}),
        (record_digits, (390, 0, prices[:], []), {}),
        (record_digits, (8, 6, prices[:9]), {"seen": ["start"]}),
        (table_as_label, (409, 100, prices[:]), {}),
    )
