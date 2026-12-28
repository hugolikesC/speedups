"""Pass the reviewed trial.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def _same(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            _same(x, y)
    else:
        assert type(a) in (int, bytes) and a == b


def _compare(target, payload):
    expected = target.direct(payload)
    for run in (special, target.strong, target.optimized):
        _same(run(payload), expected)
    return expected


def _edges():
    a = b"8 -2 3 11 -5 6 0"
    b = b"9 5 4"
    block = (a + b"\n" + b + b"\n") * 19
    long_line = b"47 " + b"10 -1 " * 45 + b"9 6"
    yield "geometry", ()
    yield "geometry", (b"", b, a, a + b"\n", b"", b"")
    yield "geometry", (block, block, block + a, block + b, block, block[2 * (len(a) + len(b) + 2):])
    yield "geometry", tuple(block + mid + block.rstrip(b"\n") for mid in
                            (b"", a + b"\n", long_line + b"\n", b + b"\n", b""))
    yield "geometry", (block + long_line, block + long_line[:-1] + b"5",
                       a + b"\n" + block, block, block[:-1], block + block)
    yield "geometry", (a + b"\n" + block, b + b"\n" + block, block, block[10 * (len(a) + len(b) + 2):])
    yield "orders", (b"6 1 1 5000\n" * 15, b"6 1 1 5000\n" * 5 + b"2 3 17 10000")
    yield "search", (b"x ReD blue red\ny a\n" * 9, b"x ReD blue red\ny b\n" * 9, b"")


def main(path):
    spec = spec_from_file_location("trial_under_test", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    previous = {}
    saved = []
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        assert samples == cases(seed)
        for name, job in samples.items():
            assert type(job) is tuple and job != previous.get(name)
            assert job[0] == "geometry" and type(job[1]) is tuple
            assert all(type(s) is bytes and s.isascii() and b"\r" not in s for s in job[1])
            assert len(repr(job)) < 2**20
            expected = _compare(target, job)
            assert len(repr(expected)) < 2**20
            saved.append((special(job), expected))
            print(seed, name, len(job[1]), "snapshots,", sum(map(len, expected)),
                  "ordered boxes,", len(repr(job)), "input characters")
        previous = samples
    for i, payload in enumerate(_edges(), 1):
        _compare(target, payload)
    for got, expected in saved:
        _same(got, expected)
    print("All cases and", i, "edge histories passed.")


if __name__ == "__main__":
    main(sys.argv[1])
