"""Run python3 -B check.py path/to/trial.py with a trusted reference module."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from competitor import competitor


def oracle(payload):
    tag, frames = payload
    width = {"departures": 6, "cartons": 8, "signal": 16}[tag]
    result = []
    for option, data in frames:
        report = []
        for pos in range(0, len(data), width):
            row = data[pos:pos+width]
            if tag == "departures":
                route = row[0]*256 + row[1]
                clock = row[2]*256 + row[3] + option
                hour, minute = divmod(clock % 1440, 60)
                answer = f"{hour:02}:{minute:02}  R{route:03}  Bay {row[4]}"
                if row[5]:
                    answer += "  late"
            elif tag == "cartons":
                a, b, c, mass = (row[j]*256 + row[j+1] for j in range(0, 8, 2))
                answer = max(mass, -((-a*b*c*option)//1_000_000))
            else:
                values = sorted(int.from_bytes(row[j:j+2], "big", signed=True) - option
                                for j in range(0, 16, 2))
                answer = values[0], values[-1]
            report.append(answer)
        result.append(tuple(report))
    return tuple(result)


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def history(seed, width):
    rng = Random(seed)
    zero, maxrow = bytes(width), b"\xff"*width
    rows = [rng.randbytes(width) for _ in range(99)]
    frames = []

    def add(option=180):
        frames.append((option, b"".join(rows)))

    add()
    add()
    add(-(1 << 31))
    add((1 << 31) - 1)
    add()
    for indices in ((0, -1), (15, 16, 31, 32, 63, 64), tuple(range(0, 99, 7))):
        for i in indices:
            rows[i] = rng.randbytes(width)
        add()
    rows[12:12] = [zero]*5
    add()
    del rows[80:89]
    add()
    rows[:0] = [maxrow, zero]
    add()
    rows[-1:] = [zero]*4
    add()
    for _ in range(16):
        start = rng.randrange(len(rows)+1)
        stop = min(len(rows), start+rng.randrange(19))
        rows[start:stop] = [rng.randbytes(width) for _ in range(rng.randrange(14))]
        add(rng.choice((180, -77, 0)))
    rng.shuffle(rows)
    add()
    return tuple(frames)


def duplicates(seed, width):
    rng = Random(seed)
    pool = [bytes(width), b"\xff"*width] + [rng.randbytes(width) for _ in range(6)]
    rows = pool * 12
    frames = []
    for option in (180, 180, 0, 180):
        rng.shuffle(rows)
        frames.append((option, b"".join(rows)))
    frames.extend([(180, b""), (180, pool[0]), (180, rng.randbytes(width*113)),
                   (180, rng.randbytes(width*113))])
    return tuple(frames)


def check(source):
    spec = spec_from_file_location("reference_trial", source)
    reference = module_from_spec(spec)
    spec.loader.exec_module(reference)
    saved = []

    def verify(payload):
        expected = oracle(payload)
        for fn in (reference.direct, reference.strong, reference.optimized, competitor):
            actual = fn(payload)
            same(actual, expected)
        saved.append((actual, expected))

    for seed in (1, 2):
        cases = reference.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        for payload in cases.values():
            verify(payload)
        for tag, width in (("departures", 6), ("cartons", 8), ("signal", 16)):
            verify((tag, history(seed, width)))
            verify((tag, duplicates(seed, width)))
    for tag, width in (("departures", 6), ("cartons", 8), ("signal", 16)):
        verify((tag, ()))
        sizes = (0, 1, 15, 16, 17, 32, 64, 97, 64, 65, 64, 16, 0)
        verify((tag, tuple((0, bytes(width*n)) for n in sizes)))
        row = bytes(range(1, width+1))
        # Numerically identical when cast to unsigned little-endian integers.
        verify((tag, tuple((180, row + bytes(width*n)) for n in (18, 34, 22, 19))))
    for actual, expected in reversed(saved):
        same(actual, expected)
    print(f"Passed {len(saved)} histories with exact types, row order and saved replies.")


if __name__ == "__main__":
    if len(sys.argv) != 2 or not __debug__:
        raise SystemExit("Run python3 -B check.py path/to/trial.py")
    check(sys.argv[1])
