"""Check full page forecasts against a scalar oracle and the supplied trial."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def reference(payload):
    _, capacity, used, batches = payload
    free = capacity - used
    writes = 0
    result = []
    for count, records in batches:
        for _ in range(count):
            for size in records:
                if size > free:
                    free = capacity
                    writes += 1
                free -= size
        result.append((capacity - free, writes))
    return tuple(result)


def validate(payload):
    assert type(payload) is tuple and len(repr(payload)) < 1 << 20
    kind, capacity, used, batches = payload
    assert type(kind) is str and kind == "pack"
    assert type(capacity) is type(used) is int and capacity >= 1 and 0 <= used <= capacity
    assert type(batches) is tuple
    for pair in batches:
        assert type(pair) is tuple
        count, records = pair
        assert type(count) is int and count >= 0
        assert type(records) is bytes and all(0 < size <= capacity for size in records)


def verify(methods, payload):
    validate(payload)
    expected = reference(payload)
    replies = []
    for method in methods:
        reply = method(payload)
        assert type(reply) is tuple and reply == expected, (method.__name__, payload)
        assert all(type(pair) is tuple and all(type(v) is int for v in pair) for pair in reply)
        replies.append(reply)
    return expected, replies


def edges():
    yield "pack", 16, 6, ((3, bytes((8, 4))), (1, bytes((4,))), (1, bytes((2,))))
    yield "pack", 1, 1, ()
    yield "pack", 1, 1, ((0, bytes((1,))), (9, b""), (1, bytes((1,))), (0, b""))
    yield "pack", 256, 0, ((129, bytes((255, 1))), (5, bytes((1, 255))))
    yield "pack", 4096, 4095, ((260, bytes((3, 8))), (3, bytes((255, 11, 8))))
    yield "pack", 31, 31, tuple((n, bytes((2, 1, 13, 5, 23))) for n in (1, 5, 6, 7, 257))
    for capacity in range(1, 4):
        for used in range(capacity + 1):
            for sizes in product(range(1, capacity + 1), repeat=2):
                records = bytes(sizes)
                yield "pack", capacity, used, ((9, records), (0, records), (17, records[::-1]))


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = special, target.direct, target.strong, target.optimized
    labels = label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        cycles = []
        for name, payload in jobs.items():
            if previous:
                assert payload != previous[name]
            saved.append(verify(methods, payload))
            batches = payload[3]
            cycles.append(sum(n for n, _ in batches))
            records = sum(n * len(word) for n, word in batches)
            assert records <= 4680
            print(seed, name, len(batches), "batches,", cycles[-1], "cycles,", records, "records")
        assert cycles[0] == cycles[1]
        previous = jobs
    for payload in edges():
        saved.append(verify(methods, payload))
    assert all(reply == expected for expected, replies in saved for reply in replies)
    print(len(saved), "jobs checked per method,", sum(len(expected) for expected, _ in saved),
          "ordered boundaries")


if __name__ == "__main__":
    main(sys.argv[1])
