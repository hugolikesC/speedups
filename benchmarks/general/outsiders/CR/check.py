"""Usage: python3 -B check.py path/to/trial.py"""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def reference(payload):
    tag, width, pitch, indices, frames = payload
    assert tag == "mesh" and 0 < width <= pitch
    assert type(indices) is type(frames) is tuple
    assert all(type(i) is int and i >= 0 for i in indices)
    assert all(type(f) is bytes and len(f) % pitch == 0 for f in frames)
    return tuple(bytes(f[i * pitch + j] for i in indices for j in range(width))
                 for f in frames)


def verify(target, payload):
    expected = reference(payload)
    for fn in (target.direct, target.strong, target.optimized, special):
        actual = fn(payload)
        assert type(actual) is tuple and all(type(v) is bytes for v in actual)
        assert actual == expected, (fn.__name__, payload[:4])
    return actual, expected


def edge_jobs():
    yield "mesh", 2, 2, (), ()
    yield "mesh", 2, 2, (), (b"", b"")
    orders = ((), (3,), (4, 4), (2, 2, 2, 2), (2, 3, 4, 5),
              (6, 4, 2, 0), (7, 5, 3, 1), (7, 6, 5, 4, 3),
              (0, 1, 4, 3, 4), (2, 2, 3, 2), (0, 2, 4, 6))
    for width, pitch in ((1, 1), (1, 3), (2, 2), (2, 3), (2, 4), (3, 6), (5, 5)):
        data = bytes(range(pitch * 8))
        for order in orders:
            yield "mesh", width, pitch, order, (data, data[::-1])


def main(path):
    spec = spec_from_file_location("reviewed", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2 and names[0] != names[1]
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    earlier = {}
    saved = []
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        assert samples == cases(seed)
        for name, payload in samples.items():
            assert type(payload) is tuple and payload != earlier.get(name)
            earlier[name] = payload
            tag, width, pitch, ids, frames = payload
            assert (width, pitch) == (2, 2) and len(frames) == 4
            h = len(ids)
            w = len(frames[0]) // (2 * h)
            assert 384 <= h <= 512 and 32 <= w <= 40
            assert all(len(frame) == 2 * w * h for frame in frames)
            assert all(i // w == y for y, i in enumerate(ids))
            steps = {b - a for a, b in zip(ids, ids[1:])}
            assert steps <= {w - 1, w, w + 1}
            assert (len(steps) == 1) == (name == "ordinary")
            got, expected = verify(target, payload)
            assert max(len(repr(payload)), len(repr(got))) < 2**20
            saved.append((got, expected))
            print(seed, name, w, h, len(repr(payload)))
    for payload in edge_jobs():
        saved.append(verify(target, payload))
    assert all(got == expected for got, expected in saved)
    print("Passed", len(saved), "jobs with exact ordered byte results.")


if __name__ == "__main__":
    if not __debug__ or len(argv) != 2:
        raise SystemExit(__doc__)
    main(argv[1])
