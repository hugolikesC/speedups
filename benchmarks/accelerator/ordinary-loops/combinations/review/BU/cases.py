"""Per-digit inspection fees on serial numbers with overlapping variable names.

The outer range uses the caller's arguments before either generator target
is bound. Later lookups see the innermost binding, even for the price list.
Reading a tariff, remapping a digit and counting matches give different bills.
"""


def inspect_fee(prices, first, /, *, count):
    return sum(prices[int(mark)] for serial in range(first, first + count)
               for mark in str(serial))


def reuse_start(first, count, prices):
    return sum(prices[int(mark)] for first in range(first, first + count)
               for mark in str(first))


def reuse_count(first, count, prices):
    return sum(prices[int(count)] for serial in range(first, first + count)
               for count in str(serial))


def reuse_both(first, count, prices):
    return sum(prices[int(first)] for count in range(first, count + first)
               for first in str(count))


def reuse_twice(first, count, prices):
    return sum(prices[int(first)] for first in range(first, first + count)
               for first in str(first))


def table_as_number(first, count, prices):
    return sum(prices[int(mark)] for prices in range(first, first + count)
               for mark in str(prices))


def table_as_digit(first, count, prices):
    return sum(prices[int(prices)] for serial in range(first, first + count)
               for prices in str(serial))


def substitute(first, count, prices, weekend):
    return sum(weekend[int(mark)] for serial in range(first, first + count)
               for mark in str(serial))


def remap(first, count, prices, groups):
    return sum(prices[groups[int(mark)]] for serial in range(first, first + count)
               for mark in str(serial))


def character_key(first, count, prices):
    return sum(prices[mark] for serial in range(first, first + count)
               for mark in str(serial))


def whole_number_key(first, count, prices):
    return sum(prices[int(serial)] for serial in range(first, first + count)
               for mark in str(serial))


def price_band(first, count, prices):
    return sum(prices[int(int(mark) > 4)] for serial in range(first, first + count)
               for mark in str(serial))


def free_marks(first, count, prices):
    return sum(prices[int(mark)] == 0 for serial in range(first, first + count)
               for mark in str(serial))


def parse_charge(first, count, prices):
    return sum(int(prices[int(mark)]) for serial in range(first, first + count)
               for mark in str(serial))


def cases():
    fees = [7, 3, 6, 0, 5, 2, 4, 1, 8, 9]
    batch = (93, 413, fees)
    text = [str(fee) for fee in fees]
    return (
        (inspect_fee, (fees, 93), {"count": 413}),
        (inspect_fee, (fees, 0), {"count": 2}),
        (reuse_start, batch, {}),
        (reuse_count, batch, {}),
        (reuse_both, batch, {}),
        (reuse_both, (8,), {"count": 5, "prices": fees}),
        (reuse_twice, batch, {}),
        (table_as_number, batch, {}),
        (table_as_number, (3, 0, fees), {}),
        (table_as_digit, (0, 413, fees), {}),
        (table_as_digit, (1, 413, fees), {}),
        (substitute, batch + (fees[::-1],), {}),
        (remap, batch + ([0, 1, 2, 0, 1, 2, 0, 1, 2, 0],), {}),
        (remap, batch + ([0] * 9 + [10],), {}),
        (character_key, batch, {}),
        (character_key, (93, 413, dict(zip("0123456789", fees))), {}),
        (whole_number_key, (7, 413, fees), {}),
        (price_band, batch, {}),
        (free_marks, batch, {}),
        (parse_charge, (93, 413, text), {}),
        (parse_charge, (2, 413, text[:9] + ["free"]), {}),
    )
