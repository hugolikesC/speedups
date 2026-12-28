"""Differential, representation and join-count checks. Run from this folder."""

from itertools import product

import trial


def audit(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for item in x:
            audit(item, depth + 1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    else:
        assert type(x) is str and x.isascii()


def oracle(tag, rows):
    if tag == "text":
        missing = opens = 0
        for ch in rows:
            if ch == "(":
                opens += 1
            elif ch == ")":
                if opens:
                    opens -= 1
                else:
                    missing += 1
        return missing, opens
    if tag == "route":
        dx, dy = 1, 0
        x = y = 0
        for t, u, v in rows:
            x += dx*u - dy*v
            y += dy*u + dx*v
            for _ in range(t):
                dx, dy = -dy, dx
        return ((1, 0), (0, 1), (-1, 0), (0, -1)).index((dx, dy)), x, y
    counts = [0] * 168
    for row in rows:
        while row:
            bit = row & -row
            counts[bit.bit_length() - 1] += 1
            row -= bit
    return tuple(sum(1 << i for i, n in enumerate(counts) if n >= k) for k in (1, 2))


def verify(payload):
    tag, source, edits = payload
    rows = list(source)
    want = []
    for i, value in edits:
        rows[i] = value
        want.append(oracle(tag, rows))
    expected = tuple(want)
    saved = []
    for method in (trial.direct, trial.strong, trial.optimized):
        answer = method(payload)
        audit(answer)
        assert answer == expected, (tag, len(rows), method.__name__)
        saved.append(answer)
    return saved, expected


def counted(payload, engine):
    tag, initial, edits = payload
    encode, join, identity = trial._ops(tag)
    calls = 0

    def combine(a, b):
        nonlocal calls
        calls += 1
        return join(a, b)

    stream = iter(edits)
    result = engine([encode(v) for v in initial], next(stream), stream,
                    encode, combine, identity, [])
    assert result == trial.direct(payload)
    n = len(initial)
    h = (n - 1).bit_length()
    assert calls <= n + 1 + n // 4 + (len(edits)-1)*h + (1 << h) - 1
    return calls


def extra():
    for text in product("().", repeat=3):
        for i, j in product(range(3), repeat=2):
            verify(("text", "".join(text), ((i, ")"), (j, "("), (i, text[i]))))
    for tag, options in (
        ("text", "()."),
        ("route", ((0, 1, -1), (3, 0, 1), (2, 8, 7), (1, 2, 3))),
        ("roster", (0, 1, 3, (1 << 167) | 1, (1 << 168) - 1)),
    ):
        for n in (1, 8, 9, 13, 31, 32, 33, 65):
            rows = tuple(options[i % len(options)] for i in range(n))
            initial = "".join(rows) if tag == "text" else rows
            verify((tag, initial, ()))
            # Both directions, repeated positions, reversions, then large jumps.
            path = list(range(n)) + list(reversed(range(n))) + [0, 0, n-1, 0, n-1, 0]
            edits = tuple((i, options[(i + step + 1) % len(options)])
                          for step, i in enumerate(path))
            payload = tag, initial, edits + ((n-1, rows[n-1]),)
            verify(payload)
            counted(payload, trial._split)


def main():
    names = trial.label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(s) is str and 0 < len(s) <= 80 and s.isascii() for s in names)
    saved = []
    previous = {}
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        for name, payload in cases.items():
            assert previous.get(name) != payload
            audit(payload)
            answers, expected = verify(payload)
            saved.append((answers, expected))
            assert max(len(repr(payload)), len(repr(expected))) < 1 << 20
            print(seed, name, "tree/split joins", counted(payload, trial._tree),
                  counted(payload, trial._split))
        previous = cases
    extra()
    assert all(reply == expected for replies, expected in saved for reply in replies)
    print("All checks passed")


if __name__ == "__main__":
    main()
