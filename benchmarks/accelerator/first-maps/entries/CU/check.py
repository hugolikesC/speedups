"""Check the parser, the cutting model and the batch implementation."""

import application as app


def compare(items, expected=None):
    direct = tuple(map(app.convert, items))
    if expected is not None:
        assert direct == expected
    assert all(type(x) is int and 0 <= x < 2**62 for x in direct)
    batch = app.fast(items)
    assert type(batch) is tuple and batch == direct
    assert all(type(x) is int for x in batch)


def generated(seed, n):
    items = app.unique(seed, n)
    assert type(items) is tuple and len(items) == len(set(items)) == n
    assert items == app.unique(seed, n)
    for ticket in items:
        assert type(ticket) is bytes and 1 <= len(ticket) <= 96
        assert all(32 <= c <= 126 for c in ticket)
        parts = ticket.split(b" ")
        assert len(parts) == 5 and all(part.isdigit() for part in parts)
        width, a, b, gap, length = map(int, parts)
        assert min(width, a, b, length) > 0 and gap >= 0
    assert len({x.rsplit(b" ", 1)[1] for x in items}) == n
    return items


def brute(w, a, b, gap, length):
    # Charge only internal gaps. Directly search both band counts.
    def across(edge):
        return max(k for k in range(w // edge + 1)
                   if k * edge + max(0, k - 1) * gap <= w)

    p, q = across(b), across(a)
    return max(i * p + j * q
               for i in range(length // a + 1)
               for j in range(length // b + 1)
               if i * a + j * b + max(0, i + j - 1) * gap <= length)


def main():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60 and "|" not in name
    assert all(32 <= ord(c) <= 126 for c in name)
    compare((), ())
    examples = (
        b"1000 600 400 0 1000",  # two panels in one band plus one rotated
        b"1000 400 600 0 1000",
        b"1002 600 400 2 1002",
        b"1002 600 400 2 1001",  # one mm too short for a mixed pair
        b"500 600 400 3 1203",
        b"350 600 400 0 1400",
        b"620 200 200 10 620",
        b"1200 600 400 0 200",
        b"1200 600 400 0 800",
    )
    compare(examples, (3, 3, 3, 2, 2, 0, 9, 0, 4))
    compare(examples[::-1] * 3 + examples[:1] * 25)
    cases = tuple((w, a, b, g, h) for w in range(1, 10)
                  for a in range(1, 6) for b in range(1, 6)
                  for g in range(3) for h in range(1, 11))
    compare(tuple(b"%d %d %d %d %d" % args for args in cases),
            tuple(brute(*args) for args in cases))
    for n in (0, 1, 17, 257, 8192):
        first, second = generated(1, n), generated(2, n)
        assert not n or first != second
        compare(first)
        compare(second)
        compare(first[::2] + first[1::2][::-1])
        mixed = first[::3] + second[::-3] + first[::3]
        compare(mixed + second[:1] * 20)
    print("Passed hand examples, 6750 exhaustive small cases and two seeds through 8192")


if __name__ == "__main__":
    main()
