"""Compare the four methods on complete paths expanded into carriage moves."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import pairwise
from math import isqrt

from workloads import cases, label, special


def walk(points, plan):
    moves = []
    for a, b in plan:
        step = 1 if a <= b else -1
        moves.extend(points[i] for i in range(a, b + step, step))
    return sum(isqrt((x - u) ** 2 + (y - v) ** 2)
               for (x, y), (u, v) in pairwise(moves))


def validate(payload):
    assert type(payload) is tuple and len(payload) == 3
    tag, points, requests = payload
    assert tag == "trail"
    assert type(points) is type(requests) is tuple
    for p in points:
        assert type(p) is tuple and len(p) == 2
        assert all(type(v) is int for v in p)
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        for path in request:
            assert type(path) is tuple
            for stroke in path:
                assert type(stroke) is tuple and len(stroke) == 2
                assert all(type(i) is int and 0 <= i < len(points) for i in stroke)
    assert len(repr(payload).encode("ascii")) < (1 << 20)


def edges():
    yield ("trail", (), ()), ()
    yield ("trail", ((4, 9),), (((), ()), (((0, 0),), ()))), (0, 0)
    points = ((0, 0), (3, 4), (6, 0), (6, 8), (6, 8))
    # Reversing the first stroke changes only its connector. The next
    # comparison repeats a stroke, and the third splits a stroke in two.
    requests = ((((0, 2), (3, 3)), ((2, 0), (3, 3))),
                (((0, 2),), ((0, 2), (2, 0), (0, 2))),
                (((0, 4),), ((0, 2), (2, 4))),
                (((0, 2), (2, 0), (0, 2)), ((0, 2),)),
                (((0, 3),), ((1, 4),)),
                ((), ((0, 2),)), (((0, 2),), ()),
                ((), ((3, 4),)), (((2, 2), (0, 0)), ()))
    yield ("trail", points, requests), (2, 20, 0, -20, -5, 10, -10, 0, -6)
    # Integer lengths must be rounded on each edge before summing.
    d = 1 << 55
    points = ((0, 0), (2, 2), (4, 4), (d + 3, 4))
    requests = (((), ((0, 2),)), ((), ((2, 3),)), (((0, 3),), ((3, 0),)))
    yield ("trail", points, requests), (4, d - 1, 0)
    # Every ordered pair of oriented strokes on three points, including
    # singletons. Reuse an old plan across several different requests.
    spans = tuple((i, j) for i in range(3) for j in range(3))
    requests = tuple(((a,), (b, a)) for a in spans for b in spans)
    yield ("trail", ((1, -4), (3, 0), (-2, 3)), requests), None


def check(path):
    spec = spec_from_file_location("reference_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    methods = trial.direct, trial.strong, trial.optimized, special
    titles = label()
    assert type(titles) is tuple and len(titles) == 2
    assert all(type(t) is str and t.isascii() and 0 < len(t) <= 80 for t in titles)
    jobs = []
    previous = None
    for seed in (1, 2):
        generated = cases(seed)
        assert type(generated) is dict and tuple(generated) == ("ordinary", "adverse")
        assert generated == cases(seed)
        for name, payload in generated.items():
            if previous is not None:
                assert payload != previous[name]
            jobs.append((payload, None))
        previous = generated
    jobs.extend(edges())
    saved = []
    replies = 0
    for payload, explicit in jobs:
        validate(payload)
        _, points, requests = payload
        want = tuple(walk(points, new) - walk(points, old) for old, new in requests)
        if explicit is not None:
            assert want == explicit
        for method in methods:
            got = method(payload)
            assert type(got) is tuple and all(type(n) is int for n in got)
            assert got == want, (method.__name__, payload, want, got)
            saved.append((got, want))
        replies += len(want)
    assert all(got == want for got, want in saved)
    print(f"OK  {len(jobs)} batches  {replies} ordered answers per method  "
          "4 methods and an expanded path reference")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/trial.py")
    check(sys.argv[1])
