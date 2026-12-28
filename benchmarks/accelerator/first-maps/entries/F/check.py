"""Check the edit ledger against separate whole-second and fractional counts."""

import application


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def clock_parts(token):
    require(len(token) == 9 and token.isdigit(), "timestamp format")
    hh, mm, ss = int(token[:2]), int(token[2:4]), int(token[4:6])
    require(mm < 60 and ss < 60, "clock fields")
    return hh * 3600 + mm * 60 + ss, int(token[6:])


def reference(row):
    require(type(row) is bytes and 1 <= len(row) <= 96, "record type or size")
    require(all(32 <= c <= 126 for c in row), "nonprintable input")
    a, b, rate, name = row.split(b",")
    require(name and len(rate) == 6 and rate.isdigit() and int(rate) > 0, "record fields")
    hz = int(rate)
    left, start = clock_parts(a)
    right, end = clock_parts(b)
    require((left, start) < (right, end), "empty or reversed interval")
    final, remainder = divmod(end * hz, 1000)
    return (right - left) * hz + final + int(remainder != 0) - start * hz // 1000


def compare(rows, expected=None):
    want = tuple(map(reference, rows))
    if expected is not None:
        require(want == expected, "hand calculation")
    for results in (tuple(map(application.convert, rows)), application.fast(rows)):
        require(type(results) is tuple, "output container")
        require(all(type(x) is int and 0 < x < 2**62 for x in results), "frame counts")
        require(results == want, "answer or ordering")
    return len(rows)


def hand():
    rows = (
        b"000000000,000001000,192000,R1-C0-ROOM",
        b"000000001,000000002,044100,R1-C1-BOOM",
        b"000059999,000100001,044100,R1-C2-BOOM",
        b"005959999,010000001,048000,R1-C3-ROOM",
        b"011015125,031015125,044100,R1-C4-SPOT",
        b"000059999,000100001,048000,R2-C0-ROOM",
        b"000059999,000100001,044100,R2-C0-SPOT",
        b"995959998,995959999,022050,R2-C1-BOOM",
    )
    expected = (192000, 45, 90, 96, 317520001, 96, 90, 23)
    total = compare(rows, expected)
    total += compare(rows[::-1] + rows, expected[::-1] + expected)
    total += compare((rows[4],) * 20, (317520001,) * 20)
    return total


def main():
    name = application.label()
    require(type(name) is str and 1 <= len(name) <= 60 and "|" not in name, "label")
    require(all(32 <= ord(c) <= 126 for c in name), "label characters")
    total = hand() + compare((), ())
    batches = []
    for seed in (1, 2):
        for n in (0, 1, 2, 13, 127, 8192):
            rows = application.unique(seed, n)
            require(type(rows) is tuple and len(rows) == len(set(rows)) == n, "unique records")
            require(application.unique(seed, n) == rows, "repeatability")
            total += compare(rows)
        batches.append(rows)
    a, b = batches
    require(a != b, "seed variation")
    total += compare(a[1::2] + a[::2])
    mixed = a[:71] + b[81:5:-1] + a[:71] + b[::19]
    total += compare(mixed + mixed[::-1])
    print("ok", total, "records")


if __name__ == "__main__":
    main()
