"""Independent date arithmetic and full-batch checks."""

from calendar import monthrange
from datetime import date, timedelta

import application as app


def check_text(value):
    assert type(value) is str and 1 <= len(value) <= 120
    assert value.isascii() and value.isprintable()


def reference(stamp):
    """Use the actual month length and step forward until a weekday."""
    text = str(stamp)
    year, month, day = int(text[:4]), int(text[4:6]), int(text[6:8])
    if day <= 15:
        lo, hi = 1, 15
    else:
        lo, hi = 16, monthrange(year, month)[1]
    start = date(year, month, lo)
    end = date(year, month, hi)
    review = end + timedelta(days=1)
    while review.isoweekday() > 5:
        review += timedelta(days=1)
    name = ("Mon", "Tue", "Wed", "Thu", "Fri")[review.isoweekday() - 1]
    return f"{start} to {end}, review {name} {review}"


def check_batch(items):
    direct = tuple(map(app.finish, map(app.prepare, items)))
    result = app.fast(items)
    assert type(result) is tuple and result == direct
    for raw, fast in zip(direct, result):
        check_text(raw)
        check_text(fast)
    return result


def hand_cases():
    cases = (
        (20240215235959, "20240215", "2024-02-01 to 2024-02-15, review Fri 2024-02-16"),
        (20240216000000, "20240216", "2024-02-16 to 2024-02-29, review Fri 2024-03-01"),
        (20240615120000, "20240615", "2024-06-01 to 2024-06-15, review Mon 2024-06-17"),
        (20241231235959, "20241231", "2024-12-16 to 2024-12-31, review Wed 2025-01-01"),
        (20250131000005, "20250131", "2025-01-16 to 2025-01-31, review Mon 2025-02-03"),
    )
    for item, value, answer in cases:
        assert app.prepare(item) == value
        assert app.finish(value) == answer
        assert reference(item) == answer
    assert check_batch(tuple(row[0] for row in cases)) == tuple(row[2] for row in cases)


def month_edges():
    # One Gregorian leap cycle plus both ends of the supported year range.
    sparse = []
    for year in (1900, *range(2000, 2400), 9998):
        items = []
        for month in range(1, 13):
            last = monthrange(year, month)[1]
            for day, time in ((1, 0), (15, 235959), (16, 0), (last, 235959)):
                items.append((year * 10000 + month * 100 + day) * 1_000_000 + time)
        assert check_batch(tuple(items)) == tuple(map(reference, items))
        sparse.extend(items[::2])

    # One label per timestamp, with no sharing across dates.
    unrelated = tuple(sparse[::2]) + tuple(sparse[1::2])
    unrelated = unrelated[:8192]
    labels = check_batch(unrelated)
    assert len(set(labels)) == len(unrelated)
    assert labels == tuple(map(reference, unrelated))


def generated(seed):
    basis = tuple(map(app.prepare, app.make(seed, 8192, 8192)))
    dates = [date(int(v[:4]), int(v[4:6]), int(v[6:])) for v in basis]
    assert all(day - dates[0] == timedelta(days=i) for i, day in enumerate(dates))
    sizes = ((0, 0), (1, 1), (32, 1), (129, 17), (257, 128),
             (8192, 1), (8192, 127), (8192, 8192))
    for n, k in sizes:
        items = app.make(seed, n, k)
        assert type(items) is tuple and len(set(items)) == len(items) == n
        assert items == app.make(seed, n, k)
        prepared = tuple(map(app.prepare, items))
        assert len(set(prepared)) == k
        for i, (stamp, value) in enumerate(zip(items, prepared)):
            assert type(stamp) is int and 0 <= stamp <= 10**15
            check_text(value)
            assert value == basis[i % k] == str(stamp)[:8]
            assert stamp % 100 < 60 and stamp // 100 % 100 < 60
            assert stamp // 10000 % 100 < 24
        answer = check_batch(items)
        permuted = items[1::2][::-1] + items[::2]
        assert check_batch(permuted) == answer[1::2][::-1] + answer[::2]
    return items


def main():
    title = app.label()
    check_text(title)
    assert len(title) <= 60 and "|" not in title
    hand_cases()
    month_edges()
    a, b = generated(1), generated(2)
    assert a != b
    mixed = a[::13] + b[::-11] + (a[0], b[-1], a[0]) * 19
    assert check_batch(mixed) == tuple(map(reference, mixed))
    assert check_batch((b[17],) * 8192) == (reference(b[17]),) * 8192
    print("Passed hand labels, month boundaries, generation, permutations and mixed batches")


if __name__ == "__main__":
    main()
