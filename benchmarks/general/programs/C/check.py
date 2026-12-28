"""Independent application oracles and small exhaustive schedule checks."""

from random import Random

import trial


def shape(obj, depth=0):
    if type(obj) is tuple:
        assert depth < 12
        for item in obj:
            shape(item, depth + 1)
    elif type(obj) is int:
        assert obj.bit_length() <= 256
    elif type(obj) is str:
        assert obj.isascii()
    else:
        assert obj is None or type(obj) in (bytes, bool)


def same(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            same(x, y)
    else:
        assert a == b


def outline(points):
    # Round the magnitude of each coordinate independently at every tick.
    vertices = [points[0]]
    commands = bytearray()
    for (x, y), (u, v) in zip(points, points[1:]):
        n = max(abs(u - x), abs(v - y))
        for j in range(1, n + 1):
            a = (2*j*abs(u - x) + n) // (2*n)
            b = (2*j*abs(v - y) + n) // (2*n)
            px = x - a if u < x else x + a
            py = y - b if v < y else y + b
            old_x, old_y = vertices[-1]
            commands.append(4 + px - old_x + 3*(py - old_y))
            vertices.append((px, py))
    vertices.append(points[0])
    area = sum(x*v - y*u for (x, y), (u, v) in zip(vertices, vertices[1:]))
    return bytes(commands), area


def groups(files):
    results = []
    for rows, count in files:
        ends = [i*rows//count for i in range(count + 1)]
        data = bytearray()
        for left, right in zip(ends, ends[1:]):
            length = right - left
            digits = max(1, (length.bit_length() + 6)//7)
            for j in range(digits):
                data.append(((length >> (7*j)) & 127) + 128*(j+1 < digits))
        results.append((bytes(data), sum(ends)))
    return tuple(results)


def frames(job):
    n, base, rate, phase, channels, lane, first = job
    chosen = [i for i in range(n) if (phase + i*rate) % base >= base-rate]
    mask = bytearray(n)
    for i in chosen:
        mask[i] = (lane+i) % channels + 1
    cursor = first+n, (phase + n*rate) % base, (lane+n) % channels
    return bytes(mask), cursor, len(chosen), sum(first+i for i in chosen)


def compare(payload):
    shape(payload)
    kind, data = payload
    expected = {"outline": outline, "index": groups, "frames": frames}[kind](data)
    for fn in (trial.optimized, trial.direct, trial.strong):
        result = fn(payload)
        same(result, expected)
        shape(result)
        assert len(repr(result)) < 1 << 20


def schedule(length, base, step, phase, low, high):
    counts = [(phase + i*step)//base for i in range(length+1)]
    picks = [b-a for a, b in zip(counts, counts[1:])]
    expected = (b"".join((low, high)[value] for value in picks),
                sum(i for i, value in enumerate(picks) if value))
    for fn in (trial._ticks, trial._events, trial._fold):
        same(fn(length, base, step, phase, low, high), expected)


def schedules():
    runs = 0
    for base in range(1, 10):
        for step in range(base + 1):
            for phase in range(base):
                for n in (0, 1, 11, 12, 13, 2*base - 1, 2*base, 2*base + 1, 35):
                    for pair in ((b"\0", b"\1"), (b"\x80\1", b"\0\xff\x02")):
                        schedule(n, base, step, phase, *pair)
                        runs += 1
    for args in ((13, 12, 9, 7), (8193, 4096, 2048, 1701), (4111, 10007, 1, 7000),
                 (29, 10**30, 1, 10**30 - 3), (500, 987, 610, 475)):
        schedule(*args, b"ABC", b"\0z")
        schedule(*args, b"", b"R")
    return runs


def check():
    names = trial.label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    previous = {}
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        saved = []
        for key, payload in jobs.items():
            assert payload != previous.get(key)
            assert len(repr(payload)) < 1 << 20
            compare(payload)
            saved.append((payload, trial.optimized(payload)))
        for payload, result in reversed(saved):
            same(trial.strong(payload), result)
        previous = jobs

        rng = Random(seed)
        for _ in range(25):
            points = tuple((rng.randrange(-65, 66), rng.randrange(-65, 66)) for _ in range(8))
            compare(("outline", points))
            compare(("index", ((rng.randrange(10**6), rng.randrange(1, 201)),)))
            base = rng.randrange(1, 200)
            compare(("frames", (rng.randrange(800), base, rng.randrange(base + 1),
                                rng.randrange(base), 5, rng.randrange(5), 900)))

    compare(("outline", ((0, 0), (1, 0), (0, 1))))
    compare(("outline", ((0, 0), (0, 1), (1, 0))))
    compare(("outline", ((7, 5), (7, 5), (-8, 5), (-8, 22), (4, 10))))
    compare(("index", ((0, 14), (4, 19), (1533, 12), (2**200, 21))))
    compare(("frames", (0, 1, 0, 0, 1, 0, 0)))
    compare(("frames", (999, 55, 55, 50, 255, 201, -1000)))
    print(f"All applications passed independent oracles, plus {schedules()} small schedule checks and boundary cases.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    check()
