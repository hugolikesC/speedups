"""Check a storage tariff across all byte counts below one decimal terabyte."""


def total_quotes(price):
    """Quote one request of each size, charging seven units plus a fee per byte."""
    return sum(size * price + 7 for size in range(1_000_000_000_000))


def witnesses():
    # Pair the smallest size with the largest, the next smallest with
    # the next largest, and so on. Each pair accounts for 999,999,999,999
    # bytes and two request fees. Even a free byte rate incurs those fees.
    total_bytes = 500_000_000_000 * 999_999_999_999
    fees = 7 * 1_000_000_000_000
    return [
        (total_quotes, (0,), {}, fees),
        (total_quotes, (), {"price": 1}, fees + total_bytes),
        (total_quotes, (2,), {}, fees + 2 * total_bytes),
        (total_quotes, (), {"price": 7}, fees + 7 * total_bytes),
        (total_quotes, (35,), {}, fees + 35 * total_bytes),
        (total_quotes, (), {"price": 99}, fees + 99 * total_bytes),
    ]
