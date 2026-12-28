"""Use the reviewed trial.py path as the first command-line argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def reference(payload):
    _, (pitch, boxes), requests = payload
    replies = []
    for span, height in requests:
        carts = []
        start = 0
        while start < len(boxes):
            cart = []
            while start < len(boxes) and (not cart or (len(cart) + 1) * pitch <= height):
                end = start + 1
                used = boxes[start]
                while end < len(boxes) and used + boxes[end] <= span:
                    used += boxes[end]
                    end += 1
                cart.append(end)
                start = end
            carts.append(tuple(cart))
        replies.append(tuple(carts))
    return tuple(replies)


def verify(payload, methods):
    want = reference(payload)
    held = []
    for fn in methods:
        got = fn(payload)
        assert type(got) is tuple and got == want, (fn.__name__, payload, want, got)
        for plan in got:
            assert type(plan) is tuple
            for cart in plan:
                assert type(cart) is tuple and all(type(i) is int for i in cart)
        held.append(got)
    return held, want


def edge_cases():
    yield ('pages', (210, (330, 260, 430, 140, 400, 250)),
           ((650, 420), (650, 419), (650, 420), (590, 630)))
    yield ('pages', (1, ()), ())
    yield ('pages', (5, (1, 2, 3)), ())
    limit = (1 << 256) - 1
    yield ('pages', (1, (limit, 0, 1, 0, limit)),
           ((limit, limit), (0, limit), (limit, 0), (1, 1)))
    # Exact fits, forced singletons, empty input, zero widths, repeated limits.
    requests = tuple(product(range(5), (0, 1, 2, 3, 4, 6, 8)))
    for length in range(5):
        for boxes in product((0, 1, 3), repeat=length):
            yield 'pages', (2, boxes), requests


def main(path):
    spec = spec_from_file_location('reviewed_trial', path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    methods = (special, trial.direct, trial.strong, trial.optimized)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(x) is str and x.isascii() and len(x) <= 80 for x in names)
    retained = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('ordinary', 'adverse')
        assert jobs == cases(seed)
        for name, job in jobs.items():
            if seed == 2:
                assert job != previous[name]
            op, data, requests = job
            pitch, boxes = data
            assert op == 'pages'
            assert all(type(t) is tuple for t in (job, data, boxes, requests))
            assert type(pitch) is int and pitch > 0
            assert all(type(x) is int and x > 0 for x in boxes)
            for pair in requests:
                assert type(pair) is tuple and len(pair) == 2
                assert all(type(x) is int and 0 <= x < 1 << 256 for x in pair)
                assert pair[0] >= max(boxes) and pair[1] >= pitch
            held, expected = verify(job, methods)
            retained.append((held, expected))
            assert max(len(repr(job)), len(repr(expected))) < 1 << 20
            print(seed, name, len(boxes), 'cartons,', len(requests), 'requests,',
                  len({w for w, h in requests}), 'spans')
        previous = jobs
    count = 0
    for job in edge_cases():
        _, expected = verify(job, methods)
        if not count:
            assert expected[0] == ((2, 4), (6,))
        count += 1
    assert all(reply == expected for held, expected in retained for reply in held)
    print(count, 'edge jobs passed. All ordered answers and types agree.')


if __name__ == '__main__':
    main(sys.argv[1])
