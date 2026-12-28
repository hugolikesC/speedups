"""Differential, format, order, retention and admission checks."""

import trial


def valid(x, depth=0):
    if type(x) is tuple:
        return depth < 12 and all(valid(item, depth + 1) for item in x)
    if type(x) is int:
        return x.bit_length() <= 256
    return (x is None or type(x) in (bytes, bool)
            or (type(x) is str and x.isascii()))


def reference(payload):
    kind, versions, requests = payload
    answers = []
    for key, a, b in requests:
        data = versions[key]
        if kind == "sum":
            answers.append(sum(data[i] for i in range(a, b)))
        elif kind == "recent":
            answers.append(any(data[i] == b for i in range(a, len(data))))
        else:
            node = a
            for _ in range(b):
                node = data[node]
            answers.append(node)
    return tuple(answers)


def check(payload, saved):
    assert valid(payload) and len(repr(payload)) < 1048576
    expect = reference(payload)
    for method in (trial.optimized, trial.strong, trial.direct):
        answer = method(payload)
        assert valid(answer) and len(repr(answer)) < 1048576
        assert answer == expect
        assert all(type(x) is type(y) for x, y in zip(answer, expect))
        saved.append((answer, expect))
    return expect


def work(payload, method, expected):
    # Observe the actual decisions on a separate replay outside the algorithms.
    kind, versions, requests = payload
    scan, build, lookup, quote = trial._kernel(kind)
    builds = reads = probes = 0

    def count_build(data):
        nonlocal builds
        builds += 1
        return build(data)

    def count_scan(data, a, b):
        nonlocal reads
        reads += 1
        return scan(data, a, b)

    def count_probe(table, a, b):
        nonlocal probes
        probes += 1
        return lookup(table, a, b)

    assert method(versions, iter(requests), count_scan, count_build,
                  count_probe, quote) == expected
    assert reads + probes == len(requests)
    return builds, reads, probes


def extra(saved):
    for kind in ("recent", "walk", "sum"):
        check((kind, (), ()), saved)
    for kind in ("sum", "recent"):
        check((kind, ((),), ((0, 0, 0),)*8), saved)

    data = (9, -3, -3, 9, 1, 7, 7)
    for kind in ("recent", "sum"):
        requests = []
        for key in (0, 1, 0):
            # Repeated broad calls, followed by all valid interval endpoints
            # or every suffix tested with present, repeated and absent codes.
            requests.extend([(key, 0, 7)]*16)
            for start in range(8):
                for value in (range(start, 8) if kind == "sum" else (-3, 1, 7, 12)):
                    requests.append((key, start, value))
        versions = data, data[::-1]
        check((kind, versions, tuple(requests)), saved)

    # Make a small jump table first and then force growth to eight rows.
    graphs = (1, 2, 3, 4, 0), (0, 0, 1, 1, 3)
    jobs = [(0, 1, 8)]*32 + [(1, 0, 1), (0, 4, 255)]
    jobs.extend((k, (t + k) % 5, t) for k in (0, 1, 0) for t in range(256))
    check(("walk", graphs, tuple(jobs)), saved)

    # Vary the amount of work around the admission threshold. Partial
    # cancellation must not substitute a result from a different version.
    jobs = ((0, 0, 7), (1, 0, 4), (0, 0, 6), (1, 0, 2), (0, 0, 7))*8
    for end in range(len(jobs) + 1):
        check(("sum", (data, data[::-1]), jobs[:end]), saved)

    # A full sum over ten values offers 8 against a price of 32. The new
    # candidate must absorb the entire old price before funding its own.
    versions = tuple(range(10)), (8,)*10
    x, y = (0, 0, 10), (1, 0, 10)
    for jobs, counts in (((x,)*4, (1, 3, 1)),
                         ((x,)*4 + (y,)*8, (2, 10, 2)),
                         ((x, y)*8, (0, 16, 0))):
        payload = "sum", versions, jobs
        assert work(payload, trial._admit, check(payload, saved)) == counts


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    extra(saved)
    first = trial.cases(1)
    print("seed job requests strong(build,scan,lookup) optimized(build,scan,lookup)")
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        for name, payload in jobs.items():
            if seed == 2:
                assert payload != first[name]
            want = check(payload, saved)
            a = work(payload, trial._on_reuse, want)
            b = work(payload, trial._admit, want)
            print(seed, name, len(want), a, b)
    assert all(answer == want for answer, want in saved)
    print("Retained outputs verified", len(saved))


if __name__ == "__main__":
    main()
