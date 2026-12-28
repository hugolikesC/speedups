"""Independent checks and counts. Run with python3 -B check.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import chain, product
from pathlib import Path
from random import Random


def load():
    spec = spec_from_file_location("trial_local", Path(__file__).with_name("trial.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plain(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for item in x:
            plain(item, depth + 1)
    elif type(x) is str:
        assert x.isascii()
    elif type(x) is int:
        assert x.bit_length() <= 256
    else:
        assert x is None or type(x) in (bytes, bool)


def oracle(payload):
    kind, x, size, data, requests = payload
    states = [x]
    if kind == "smooth":
        for value in data:
            states.append((states[-1] + value) // 2)
    elif kind == "stock":
        for add, take in zip(*data):
            states.append(max(0, min(size, states[-1] + add) - take))
    else:
        for focus in data:
            states.append(min(focus, max(focus - size + 1, states[-1])))
    result = []
    for points in requests:
        picked = tuple(states[p] for p in points)
        if kind == "smooth":
            result.append(bytes(picked))
        elif kind == "viewport":
            result.append(tuple((y, y + size) for y in picked))
        else:
            result.append(picked)
    return tuple(result)


def verify(m, payload):
    expected = oracle(payload)
    kind, x, size, data, requests = payload
    for method in (m.direct, m.strong, m.optimized):
        reply = method(payload)
        plain(reply)
        assert reply == expected and repr(reply) == repr(expected)
    advance, upper = m._process(kind, size)
    runs = {}

    def counted(data, size, a, b, state):
        runs.setdefault(b, []).append(b - a)
        return advance(data, size, a, b, state)

    got = m._snapshots(counted, upper, data, size, x, requests)
    assert m._output(kind, size, got, requests) == expected
    assert set(runs) == set(chain.from_iterable(requests))
    lengths = list(chain.from_iterable(runs.values()))
    visits = sum(lengths)
    hits = sum(len(r) == 2 for r in runs.values())
    failed = sum(len(r) == 3 for r in runs.values())
    assert failed <= hits + 2
    assert visits <= max(runs, default=0) + 4 * m._WINDOW
    return (sum(map(len, requests)), len(runs), max(runs, default=0),
            visits, len(lengths), hits, failed)


def edges(m):
    for views in ((), ((),), ((0, 0),)):
        verify(m, ("stock", 0, 0, (b"", b""), views))
    data = bytes(48) + bytes([20]) + bytes(15), bytes(63) + bytes([3])
    example = "stock", 4, 20, data, ((64, 0, 64),)
    assert m.optimized(example) == ((17, 4, 17),)
    verify(m, example)
    points = ((257, 63, 64, 0, 257), (), (193, 128, 64, 65, 127))
    for value in (0, 1, 73, 254, 255):
        for initial in (0, 255):
            verify(m, ("smooth", initial, 255, bytes([value]) * 257, points))
    # A constant mid-gray can leave endpoints one unit apart indefinitely.
    for width in (1, 2, 13, 255, 256):
        for initial in (0, 256 - width):
            verify(m, ("viewport", initial, width, bytes(range(256)) + b"0", points))

    # Exhaust every six-gap pattern of forgetting and retaining the past.
    for pattern in product((0, 1), repeat=6):
        supply = b"".join(bytes(48) + bytes([32 * bit]) + bytes(15) for bit in pattern)
        views = (tuple(range(64, 385, 64)),)
        result = verify(m, ("stock", 15, 32, (supply, bytes(384)), views))
        stop = next((i + 2 for i in range(5) if pattern[i:i+2] == (0, 0)), 6)
        hits = sum(pattern[:stop])
        assert result[-2:] == (hits, stop - hits)
        assert result[3] == 384 + 32 * (stop - 2 * hits)


def main():
    m = load()
    names = m.label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(s) is str and s.isascii() and 1 <= len(s) <= 80 for s in names)
    saved = []
    print("seed case outputs unique direct/strong_steps optimized_steps spans hits misses")
    for seed in (1, 2):
        jobs = m.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == m.cases(seed)
        for tag, payload in jobs.items():
            plain(payload)
            assert len(repr(payload)) < 2**20
            print(seed, tag, *verify(m, payload))
            reply = m.optimized(payload)
            assert len(repr(reply)) < 2**20
            saved.append((reply, oracle(payload)))
        if seed == 1:
            old = jobs
        else:
            assert all(jobs[k] != old[k] for k in jobs)
        rng = Random(seed)
        for _ in range(12):
            stream = bytes(int(rng.random() * 256) for _ in range(1024))
            views = tuple(tuple(int(rng.random() * 1025) for _ in range(i))
                          for i in range(5))
            verify(m, ("smooth", 175, 255, stream, views))
            verify(m, ("stock", 200, 300, (stream, stream[::-1]), views))
            verify(m, ("viewport", 45, 19, stream, views))
    edges(m)
    del m
    assert all(reply == expected for reply, expected in saved)
    print("checks passed")


if __name__ == "__main__":
    main()
