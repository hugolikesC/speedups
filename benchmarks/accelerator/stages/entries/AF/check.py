"""Independent checks for the parcel display pipeline."""

import application


def plain_text(value):
    return (type(value) is str and value.isascii() and value.isprintable()
            and 1 <= len(value) <= 120)


def expected(record):
    reference, route, size, grams = record.split(" ")
    assert len(reference) == 14 and reference.isdigit()
    services = {"E": "Economy", "S": "Standard", "P": "Priority", "X": "Express"}
    service = services[route[0]]
    dimensions = tuple(map(int, size.split("x")))
    parts = []
    for mm in dimensions:
        whole, tenths = divmod(mm, 10)
        parts.append(str(whole) + (f".{tenths}" if tenths else ""))
    a, b, c = dimensions
    volume_grams = (a * b * c + 4999) // 5000
    whole, extra = divmod(max(int(grams), volume_grams), 1000)
    if extra > 500:
        whole += 1
    kg = str(whole) + (".5" if 0 < extra <= 500 else "")
    return f"{service} zone {int(route[1:])} - Box {' x '.join(parts)} cm - {kg} kg band"


def compare(records, answers=None):
    direct = tuple(map(application.finish, map(application.prepare, records)))
    actual = application.fast(records)
    assert type(actual) is tuple and actual == direct
    assert all(map(plain_text, actual)) and all(map(plain_text, direct))
    if answers is not None:
        assert actual == answers


def examples():
    # Include exact volume and mass boundaries and the next step above each.
    profiles = (
        "P07 300x200x120 00950",
        "S02 250x200x100 01000",
        "S02 250x200x100 01001",
        "X16 305x215x075 02251",
        "E01 100x100x250 00500",
        "E01 101x100x250 00500",
        "X16 300x200x120 01400",
        "P07 300x200x120 01501",
        # 500.25 grams by volume must cross the 500 gram boundary.
        "E01 050x075x667 00500",
    )
    answers = (
        "Priority zone 7 - Box 30 x 20 x 12 cm - 1.5 kg band",
        "Standard zone 2 - Box 25 x 20 x 10 cm - 1 kg band",
        "Standard zone 2 - Box 25 x 20 x 10 cm - 1.5 kg band",
        "Express zone 16 - Box 30.5 x 21.5 x 7.5 cm - 2.5 kg band",
        "Economy zone 1 - Box 10 x 10 x 25 cm - 0.5 kg band",
        "Economy zone 1 - Box 10.1 x 10 x 25 cm - 1 kg band",
        "Express zone 16 - Box 30 x 20 x 12 cm - 1.5 kg band",
        "Priority zone 7 - Box 30 x 20 x 12 cm - 2 kg band",
        "Economy zone 1 - Box 5 x 7.5 x 66.7 cm - 1 kg band",
    )
    rows = tuple(f"{i:014d} {p}" for i, p in enumerate(profiles, 1))
    assert tuple(map(application.prepare, rows)) == profiles
    assert tuple(map(expected, rows)) == answers
    compare(rows, answers)
    compare(rows[::-1] + rows * 3, answers[::-1] + answers * 3)
    compare((), ())


def main():
    name = application.label()
    assert plain_text(name) and len(name) <= 60 and "|" not in name
    examples()
    pools = []
    for seed in (1, 2):
        pool = application.make(seed, 8192, 8192)
        pools.append(pool)
        by_residue = tuple(map(application.prepare, pool))
        for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (513, 255),
                     (8192, 127), (8192, 8191), (8192, 8192)):
            rows = application.make(seed, n, k)
            assert type(rows) is tuple and len(set(rows)) == len(rows) == n
            assert rows == application.make(seed, n, k)
            assert all(map(plain_text, rows))
            profiles = tuple(map(application.prepare, rows))
            assert all(map(plain_text, profiles)) and len(set(profiles)) == k
            assert profiles == tuple(by_residue[i % k] for i in range(n))
            compare(rows, tuple(map(expected, rows)))
            compare(rows[1::2] + rows[::2][::-1])

    left, right = pools
    assert left != right
    assert tuple(map(application.prepare, left)) != tuple(map(application.prepare, right))
    mixed = left[::41] + right[::-53] + left[3:21] * 7 + right[:17] * 5
    compare(mixed, tuple(map(expected, mixed)))
    compare(mixed[::-1] + mixed)


if __name__ == "__main__":
    main()
