"""Untimed fanout checks. Run python -IBS edges.py [path/to/_fanout.EXT.so]."""
import importlib.util
import sys
from collections import Counter
from operator import itemgetter
from pathlib import Path


def model(rows, primary, secondary, limit):
    """Valid inputs only. Group independently of the eager oracle."""
    first, second = (f if callable(f) else itemgetter(f) for f in (primary, secondary))
    groups = {}
    for row in rows:
        groups.setdefault(first(row), []).append(row)
    answer = []
    for key in sorted(groups):
        group = groups[key]
        if len(group) > 1:
            group.sort(key=second)
        answer.extend(group)
        if limit is not None and len(answer) >= limit:
            break
    return tuple(answer[:limit])


def check(rank, name, pairs, limits):
    # A row comparison would reverse exact ties. Check identities directly.
    rows = tuple((x, y, -i) for i, (x, y) in enumerate(pairs))
    eager = tuple(sorted(rows, key=itemgetter(0, 1)))
    freq = Counter(r[0] for r in rows)
    for k in limits:
        want = eager[:k]
        touched = {r[0] for r in want}
        needed = bytes(x in touched and freq[x] > 1 for x, _, _ in rows)
        for mask in (0, 1, 2, 3):
            calls = [bytearray(len(rows)), bytearray(len(rows))]

            def reader(side):
                def read(row):
                    i = -row[2]
                    if row is not rows[i] or calls[side][i]:
                        raise AssertionError((name, k, mask, "wrong or repeated row", side, i))
                    calls[side][i] = 1
                    return row[side]
                return read

            a, b = (reader(j) if mask & (1 << j) else j for j in (0, 1))
            got = rank(rows, a, b, limit=k)
            if (type(got) is not tuple or len(got) != len(want)
                    or any(x is not y for x, y in zip(got, want))):
                raise AssertionError((name, k, mask, "order or identity"))
            if mask & 1 and not all(calls[0]):
                raise AssertionError((name, k, mask, "missing primary"))
            if mask & 2 and calls[1] != needed:
                raise AssertionError((name, k, mask, "secondary coverage"))
    return 4 * len(limits)


def cases():
    limits = (65, 127, 128, 129, 257, None)
    small = ("", "\0", "\0\0", "\0\x01", "\x01", "\x7f", "\x80", "ÿ", "ÿ\0",
             "ÿÿ", "ÿ" * 7, "ÿ" * 8, "x" * 80 + "\0", "x" * 80)
    # Some different prefixes saturate to exactly the same 64-bit word.
    wide = ("ÿÿĀ", "ÿĀ", "Ā", "Ā\0", "Ā\0\0", "Ω", "\ud800", "\udfff",
            "\uffff", "\U00010000", "\U0010ffff")
    for d in (*range(9), 81):
        stem = ("x\0ÿ" * 27)[:d]
        for kind, pool in (("bytes", [(stem + s).encode("latin1") for s in small]),
                           ("text", [stem + s for s in small + wide])):
            # Repeated exact ties, clipped prefixes and late NULs on each side.
            keys = [pool[(13 * i + 5) % len(pool)] for i in range(321)]
            yield f"{kind} primary {d}", [(x, i % 3) for i, x in enumerate(keys)], limits
            yield f"{kind} secondary {d}", [(0, x) for x in keys], limits

    # Descend all eight histogram levels into a bucket with only length tags.
    core = [b"\0" * (i % 8) for i in range(255, -1, -1)]
    spikes = [b"\0" * i + b"\xff" for i in range(7)]
    yield "exact tags", [(x, 0) for x in spikes + core], limits
    yield "sorted words, reversed suffix", [(b"1234567" + bytes([i // 2]), 0)
                                              for i in range(320, -1, -1)], limits

    # 65 singletons, a 256-way cutoff, then an irrelevant 128-way tie.
    # At k=97 and 98 the secondary algorithm changes from heap to full group.
    prefix = "hello!\0"
    tags = list(range(65)) + [65] * 256 + [66] * 128
    cuts = (65, 66, 97, 98, 193, 320, 321, 322, None)
    big = 1 << 1024
    numbers = (-(1 << 63), -1, 0, (1 << 63) - 1, 1 << 63, -big, big, big + 1)
    for kind, pool in (("wide", wide), ("big", numbers)):
        pairs = [(prefix + chr(v), pool[i % len(pool)]) for i, v in enumerate(tags)]
        yield f"crossing {kind}", pairs[::-1], cuts

    # Late conversion to arbitrary precision with negative and positive outliers.
    for n in (127, 128, 129, 513):
        values = [i % 5 - 2 for i in range(n - 3)] + [big + 1, -big, big]
        pairs = [(v, wide[i % len(wide)]) for i, v in enumerate(values)]
        yield f"big primary {n}", pairs, (65, n - 1, n, n + 1, big, None)
        yield f"big secondary {n}", [(0, v) for v in values], limits


if __name__ == "__main__":
    rank = model
    if len(sys.argv) == 2:
        spec = importlib.util.spec_from_file_location("_fanout", Path(sys.argv[1]).resolve(strict=True))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        rank = module.rank
    elif len(sys.argv) != 1:
        raise SystemExit(__doc__)
    total = sum(check(rank, *case) for case in cases())
    print(f"{rank.__module__}: {total} fanout edge checks passed")
