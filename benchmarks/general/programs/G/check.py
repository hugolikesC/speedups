"""Run the differential and interface checks with python3 -B check.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path


def load():
    spec = spec_from_file_location("range_job", Path(__file__).with_name("trial.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate(x, depth=0):
    if type(x) is tuple:
        assert depth < 12
        for part in x:
            validate(part, depth + 1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    elif type(x) is str:
        assert x.isascii()
    else:
        assert type(x) in (bool, bytes) or x is None


def expected(kind, rows, requests):
    def one(row):
        if kind == "ink":
            return bin(row).count("1")
        if kind == "packets":
            return tuple(int.from_bytes(row[a:b], "little", signed=signed)
                         for a, b, signed in ((0, 4, False), (4, 6, True),
                                              (6, 8, True), (8, 10, True), (10, 12, False)))
        assert kind == "tabs"
        parts = []
        col = 0
        for char in row:
            piece = " " * (8 - col % 8) if char == "\t" else char
            parts.append(piece)
            col = 0 if char in "\r\n" else col + len(piece)
        return "".join(parts)

    return tuple(tuple(one(row) for row in rows[a:b]) for a, b in requests)


def compare(job, payload):
    want = expected(*payload)
    for method in (job.direct, job.strong, job.optimized):
        answer = method(payload)
        assert answer == want, method.__name__
        validate(answer)
    return want


def counts(job, payload, want):
    kind, rows, requests = payload
    domain = range(len(rows))
    positions = [i for a, b in requests for i in domain[a:b]]
    values = len({rows[i] for i in positions})
    span = max(positions) - min(positions) + 1
    demand = len(positions)
    union = len(set(positions))
    calls = []
    convert = job._converter(kind)

    def counted(row):
        nonlocal count
        count += 1
        return convert(row)

    for algorithm in (job._separate, job._control, job.map_ranges, job._by_value):
        count = 0
        assert algorithm(counted, rows, requests) == want
        calls.append(count)
    assert calls == [demand, span if demand >= span else values, union, values]
    return calls


def examples(job):
    labels = job.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    previous = None
    print("seed case requests direct strong optimized value_only input_repr output_repr")
    for seed in (1, 2):
        jobs = job.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == job.cases(seed)
        for name, payload in jobs.items():
            if previous:
                assert payload[1] != previous[name][1] and payload[2] != previous[name][2]
            validate(payload)
            snapshot = repr(payload)
            want = compare(job, payload)
            calls = counts(job, payload, want)
            assert repr(payload) == snapshot
            sizes = len(snapshot), len(repr(want))
            assert max(sizes) < 1 << 20
            print(seed, name, len(payload[2]), *calls, *sizes)
        for name in reversed(jobs):
            payload = jobs[name]
            assert job.optimized(payload) == job.strong(payload) == job.direct(payload)
        previous = jobs


def boundaries(job):
    limit = 1 << 255
    spans = ((2, 2), (2, None), (-3, -1), (0, 3), (0, 3), (3, 0),
             (None, None), (-limit, limit), (limit, None), (0, 1))
    packet = bytes.fromhex("ff ff ff ff 00 80 ff 7f ff ff 00 00")
    for kind, rows in (("packets", (bytes(12), packet, b"\xff"*12, packet)),
                       ("tabs", ("\tX", "\t", "ab\n\tcd\r\tef", "", "\tX")),
                       ("ink", (0, -7, 1, limit, -limit, limit-1))):
        for data in (rows, ()):
            for requests in (spans, (), ((None, None),), ((4, 0), (2, 2))):
                compare(job, (kind, data, requests))


def triples(job):
    # Verify the actual visitor trace, including positions with equal answers.
    rows = (0, 1, 2, 3)
    spans = [(a, b) for a in range(4) for b in range(a+1, 5)]
    spans += [(0, 0), (3, 1), (-2, None), (None, -1), (-90, 90), (8, 9)]

    def visit(i):
        seen.append(i)
        return None if i % 2 else i

    count = 0
    for requests in product(spans, repeat=3):
        seen = []
        want = tuple(tuple(None if i % 2 else i for i in rows[a:b]) for a, b in requests)
        assert job.map_ranges(visit, rows, requests) == want
        assert seen == sorted({i for a, b in requests for i in rows[a:b]})
        payload = ("ink", rows, requests)
        assert job.direct(payload) == job.strong(payload) == job.optimized(payload)
        count += 1
    print(count, "ordered triples passed")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O to enable checks")
    trial = load()
    examples(trial)
    boundaries(trial)
    triples(trial)
    print("All checks passed.")
