"""Count write credits for a log that copies its old records on each append.

Appending record i costs two fixed credits plus rate credits for each of the
i earlier records. All streams use the same tariff, so callers can omit the
stream number. The record count can be large even when the rate is small.
"""


def log_credits(count, stream=1, *, rate):
    return sum(i * rate + 2 for i in range(count))


def batch_credits(start, stop, stream=1, *, rate):
    total = 0
    for i in range(start, stop):
        total += i * rate + 2
    return total


def witnesses():
    # Add the bill to its reversal. Every pair costs the first price plus
    # the last price. Halve only after multiplying by the number of records.
    rows = []
    for count, rate in (
        (1_000_000, 3),
        (1_000_001, 0),
        (4_294_967_297, 7),
        (100_000_000_001, 1),
    ):
        expected = count * (4 + (count - 1) * rate) // 2
        rows.append((log_credits, (count,), {"rate": rate}, expected))

    # With a rate of two, the prices are the even numbers from 2 to 2*count.
    # Supply the entire request by name, with the small rate first.
    count = 1_000_000_000_000_000
    rows.append((log_credits, (), {"rate": 2, "count": count}, count * (count + 1)))

    for start, stop, rate in (
        (1, 1_000_002, 5),
        (999_999_999_000_000, 1_000_000_000_000_000, 9),
        (3, 500_000_000_004, 11),
    ):
        expected = (stop - start) * (4 + (start + stop - 1) * rate) // 2
        rows.append((batch_credits, (start,), {"rate": rate, "stop": stop}, expected))
    return rows
