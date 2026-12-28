"""Differential checks, including fragmented masks and the accounting boundaries."""

from itertools import product
from pathlib import Path
from random import Random
import sys


def reference(flags, columns):
    if not flags:
        return tuple(b"" for column in columns)
    out = []
    for column in columns:
        width = len(column) // len(flags)
        out.append(bytes(x for i, x in enumerate(column) if flags[i // width]))
    return tuple(out)


def compare(module, flags, columns):
    expected = reference(flags, columns)
    for fn in (module.direct, module.borrowed_rows, module.sliced_runs, module.select):
        result = fn(flags, *columns)
        assert type(result) is tuple and all(type(x) is bytes for x in result)
        assert result == expected
    log = {}
    assert module._run(flags, columns, "auto", log) == expected
    assert log["returned"] == sum(map(len, expected))
    assert log["written"] == (0 if all(flags) else log["returned"])
    assert log["checked"] == len(flags) * (1 if all(flags) else 2)
    assert 0 <= log["search"] <= len(flags)
    if 0 < sum(flags) < len(flags):
        # Construct all maximal intervals independently of the search strategy.
        starts = [i for i, bit in enumerate(flags) if bit and (i == 0 or not flags[i-1])]
        stops = [i+1 for i, bit in enumerate(flags) if bit and (i+1 == len(flags) or not flags[i+1])]
        intervals = list(zip(starts, stops))
        limit = max(1, sum(flags) // 8)
        expected_plan = intervals if len(intervals) <= limit else None
        assert module._spans(flags, sum(flags), True, None) == expected_plan
        assert module._spans(flags, sum(flags), False, None) == intervals
        assert log["planned"] <= limit
        if expected_plan:
            assert log["planned"] == len(intervals) and log["search"] == stops[-1]
    return log


def boundaries(m):
    def case(flags, widths):
        data = tuple((bytes(range(256)) * (1 + len(flags) * w // 256))[:len(flags)*w]
                     for w in widths)
        return compare(m, flags, data)

    ones, zero = b"\x01", b"\x00"
    long = (ones * 64 + zero) * 4
    near = long[1:]
    assert case(long, (4,))["mode"] == "views"
    assert case(near, (4,))["mode"] == "slices"
    mixed = case((ones * 16 + zero * 4) * 13, (1, 7, 32))
    assert mixed["mode"] == "rows/slices/views"
    assert mixed["views"] == 14 and mixed["temporary"] == 7 * 16 * 13
    split = case((zero + ones) * 256, (1, 4, 256))
    assert split["mode"] == "rows/rows/views"
    assert split["planned"] == 8 and split["views"] == 257
    assert split["gate"] > 0 and split["filter"] == 3 * 512
    # A short, fragmented prefix followed by enough long runs to use views.
    for tail in (0, 512):
        flags = (ones + zero) * 8 + ones * 512 + zero * tail
        got = case(flags, (8,))
        assert got["mode"] == "views" and got["search"] == 528
        assert bool(got["gate"]) == bool(tail)
    for k in (7, 8, 9):
        log = case((ones * k + zero) * 20, (8,))
        assert log["mode"] == ("rows" if k < 8 else "slices")
    one = case(zero * 2000 + ones * 500 + zero * 9000, (1, 8))
    assert one["mode"] == "single" and one["search"] == 2500
    assert one["temporary"] == 0 and one["read"] == one["written"] == 4500


def movement(m):
    # The three application examples have multibyte fields and long runs.
    for name, flags, columns in m._examples():
        if name not in ("inventory", "recording", "raster"):
            continue
        expected = reference(flags, columns)
        size = sum(map(len, expected))
        k, c = sum(flags), len(columns)
        r = sum(x == 1 and y == 0 for x, y in zip(flags, bytes(1) + flags))
        for policy, pieces, views, extra in (
            ("rows", k*c, 0, size), ("borrow", 0, (k+1)*c, 0),
            ("slices", r*c, 0, size), ("auto", 0, (r+1)*c, 0)
        ):
            stats = {}
            assert m._run(flags, columns, policy, stats) == expected
            assert (stats["slices"], stats["views"]) == (pieces, views)
            assert stats["read"] == size + extra
            assert stats["temporary"] == extra and stats["written"] == size
            assert stats["gate"] == 0
            if policy in ("auto", "slices"):
                assert stats["planned"] == r and stats["filter"] == 0
            else:
                assert stats["planned"] == 0 and stats["filter"] == c*len(flags)


def main():
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import experiment as m

    rng = Random(1)
    for n in range(11):
        data = tuple(rng.randbytes(n * w) for w in (1, 3, 8))
        for flags in product((0, 1), repeat=n):
            compare(m, bytes(flags), data)
    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(100):
            n = rng.randrange(1, 400)
            runs = bytearray()
            while len(runs) < n:
                runs.extend(bytes([rng.randrange(2)]) * rng.randrange(1, 50))
            columns = tuple(rng.randbytes(n * w) for w in (1, rng.randrange(2, 65)))
            compare(m, bytes(runs[:n]), columns)
    boundaries(m)
    movement(m)
    for _, flags, columns in m._examples():
        compare(m, flags, columns)
    bad = [
        (TypeError, (b"\1",)), (TypeError, (bytearray(b"\1"), b"x")),
        (TypeError, (b"\1", bytearray(b"x"))),
        (ValueError, (b"", b"x")), (ValueError, (b"\0", b"")),
        (ValueError, (b"\1\2", b"xx")), (ValueError, (b"\1\0", b"xyz")),
    ]
    for exc, args in bad:
        try:
            m.select(*args)
        except exc:
            continue
        raise AssertionError("bad input was accepted")
    print("OK 2047 binary masks, 200 generated cases, thresholds, applications and errors")


if __name__ == "__main__":
    main()
