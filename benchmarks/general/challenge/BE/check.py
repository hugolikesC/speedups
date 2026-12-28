"""Pass the reviewed trial.py as the sole command line argument."""

from random import Random
from runpy import run_path
from sys import argv

from competitor import competitor


def equal(a, b):
    assert type(a) is type(b)
    if type(b) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            equal(x, y)
    else:
        assert type(b) is int and a == b


def replay(payload):
    kind, initial, tape, edits = payload
    results = []
    for start, count, put in ((0, 0, ()),) + edits:
        assert 0 <= start <= start + count <= len(tape)
        tape = tape[:start] + put + tape[start + count:]
        slots = list(initial)
        out = []
        for lane, arg in tape:
            value = slots[lane]
            if kind == "paint":
                color, alpha = arg
                old, new = value.to_bytes(3, "big"), color.to_bytes(3, "big")
                rgb = bytes((a * (255 - alpha) + b * alpha + 127) // 255
                            for a, b in zip(old, new))
                value = int.from_bytes(rgb, "big")
            elif kind == "stock":
                if value + arg >= 0:
                    value += arg
            else:
                release, duration = arg
                value = max(value, release) + duration
            slots[lane] = value
            out.append(value)
        results.append((tuple(out), tuple(slots)))
    return tuple(results)


def generated(seed):
    rng = Random(seed)
    pick = rng.randrange
    for kind in ("stock", "paint", "schedule"):
        for size in (1, 5, 256):
            def event():
                if kind == "stock":
                    arg = pick(-12, 14)
                elif kind == "paint":
                    arg = pick(1 << 24), pick(256)
                else:
                    arg = pick(30), pick(10)
                return pick(size), arg

            initial = tuple(pick(25) for _ in range(size))
            tape = tuple(event() for _ in range(20))
            edits = []
            n = len(tape)
            for _ in range(24):
                pos = pick(n + 1)
                drop = pick(min(n - pos, 5) + 1)
                insert = tuple(event() for _ in range(pick(6)))
                edits.append((pos, drop, insert))
                n += len(insert) - drop
            yield kind, initial, tape, tuple(edits)


def edge_cases():
    # Same slot removed twice, moved receipts, unchanged entry and full deletion.
    yield ("stock", (5, 3), ((0, -4), (1, 2), (0, -3), (0, 6)),
           ((0, 3, ((0, -3), (0, -1))), (1, 0, ((1, -2),)),
            (0, 4, ()), (0, 0, ()), (0, 0, ((1, 2),))))
    # The busy certificate must stop on a left shift, delayed job or zero duration.
    line = tuple((0, (i, 1)) for i in range(8))
    for edit in ((1, 5, ()), (1, 1, ((0, (9, 2)),)), (2, 1, ((0, (0, 0)),))):
        yield ("schedule", (0,), line,
               ((4, 1, ((0, (3, 2)),)), edit, (1, 1, ()), (0, 0, ((0, (1, 3)),))))
    yield ("schedule", (3,), (), ((0, 0, ((0, (1, 1)), (0, (2, 4)))),
                                  (1, 1, ()), (0, 1, ()), (0, 0, ())))
    # Channel extremes, every opacity and the largest slot number.
    strokes = tuple((255, (0xFF00FF if i % 2 else 0x00FF00, i)) for i in range(256))
    yield ("paint", (0xAABBCC,) * 256, strokes,
           ((0, 1, ((255, (0x0102FE, 128)),)), (50, 50, ()), (206, 0, strokes[:2])))


def main(path):
    target = run_path(path)
    saved = []
    for seed in (1, 2):
        cases = target["cases"](seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        for payload in cases.values():
            expected = target["direct"](payload)
            got = competitor(payload)
            equal(got, expected)
            equal(got, target["strong"](payload))
            equal(got, target["optimized"](payload))
            saved.append((got, expected))
        for payload in generated(seed):
            equal(competitor(payload), replay(payload))
    for payload in edge_cases():
        equal(competitor(payload), replay(payload))
    for a in range(255 * 255 + 1):
        y = a + 128
        assert (y + (y >> 8)) >> 8 == (a + 127) // 255
    for got, expected in saved:
        equal(got, expected)
    print("Full histories and exact types passed for both seeds and synthetic edits.")


if __name__ == "__main__":
    main(argv[1])
