"""Run with the reviewed trial.py path as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from workloads import cases, label, special


def compare(target, payload):
    kind, versions, requests = payload
    assert type(payload) is tuple and type(kind) is str and kind == "walk"
    assert type(versions) is type(requests) is tuple
    for links in versions:
        assert type(links) is tuple
        assert all(type(v) is int and 0 <= v < len(links) for v in links)
    for request in requests:
        assert type(request) is tuple and all(type(x) is int for x in request)
        key, start, ticks = request
        assert 0 <= key < len(versions) and 0 <= start < len(versions[key])
        assert 0 <= ticks <= 255
    expected = target.direct(payload)
    assert type(expected) is tuple and len(expected) == len(requests)
    assert all(type(i) is int for i in expected)
    replies = []
    for method in (special, target.strong, target.optimized):
        reply = method(payload)
        assert type(reply) is tuple and all(type(i) is int for i in reply)
        assert reply == expected, (method.__name__, payload, reply, expected)
        replies.append(reply)
    return expected, replies


def edges(target):
    compare(target, ("walk", (), ()))
    # Known rotations seen from different offsets, fixed slots and equal
    # start indices in distinct versions. Exercise every supported duration.
    versions = ((1, 2, 0, 3), (0, 3, 1, 2))
    req = tuple((i % 2, (i // 2) % 4, i) for i in range(256))
    compare(target, ("walk", versions, req + req[::-1]))
    long_ring = tuple(range(1, 257)) + (0,)
    compare(target, ("walk", (long_ring,), ((0, 256, 255), (0, 0, 0),
                                             (0, 256, 1), (0, 0, 255))))
    # Include all maps on three vertices, even ones with transient states.
    requests = tuple((0, start, ticks) for start in range(3)
                     for ticks in (0, 1, 2, 3, 4, 11, 27, 255))
    for mapping in product(range(3), repeat=3):
        compare(target, ("walk", (mapping,), requests))


def main(path):
    source = spec_from_file_location("review_target", path)
    target = module_from_spec(source)
    source.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2 and names[0] != names[1]
    assert all(type(s) is str and 0 < len(s) <= 80 and s.isascii() for s in names)
    history = []
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and list(jobs) == ["ordinary", "adverse"]
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert job != previous.get(name)
            assert len(repr(job)) < 2**20
            _, versions, requests = job
            for links in versions:
                assert links[0] == 0 and sorted(links) == list(range(len(links)))
            steps = sum(t for _, _, t in requests)
            assert steps < 40000
            history.append(compare(target, job))
            print(seed, name, len(versions), "palettes", len(requests), "queries", steps, "ticks")
        previous = jobs
    edges(target)
    for truth, replies in history:
        assert all(reply == truth for reply in replies)
    print("All comparisons and retained replies passed.")


if __name__ == "__main__":
    main(argv[1])
