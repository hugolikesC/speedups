"""Pass the path to the trial module as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from workloads import _summary, cases, label, special


def reference(payload):
    _, rules, timeline, _, edits = payload
    live = list(timeline)
    answers = []
    for pos, code, count in edits:
        live[pos] = code
        for current in live:
            count = max(0, min(255, count + rules[current]))
        answers.append(count)
    return tuple(answers)


def edge_jobs():
    rates = (-255, -90, 0, 93, 255)
    yield "charge", rates, (2,), None, ()
    yield "charge", rates, (2,), None, ((0, 2, 74), (0, 0, 255), (0, 4, 0))
    # Clamp after each step, including when the net change is zero.
    yield "charge", (-20, 20), (0, 1), None, ((0, 0, 0), (1, 1, 255))
    yield "charge", rates, (0, 3, 1, 4, 1, 2, 2, 1, 3), None, (
        (0, 4, 255), (8, 1, 50), (0, 2, 4), (8, 3, 5), (3, 0, 255))
    for seed in (1, 2):
        draw = Random(seed).random
        rates = tuple(int(511 * draw()) - 255 for _ in range(24)) + (0, 0)
        for n in (2, 3, 7, 8, 9, 15, 16, 17, 35, 65, 119):
            initial = tuple(int(draw() * len(rates)) for _ in range(n))
            edits = tuple((int(draw() * n), int(draw() * len(rates)), int(draw() * 256))
                          for _ in range(23))
            yield "charge", rates, initial, None, edits


def main(path):
    spec = spec_from_file_location("subject", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = (special, target.direct, target.strong, target.optimized)
    held = []

    def compare(job):
        expected = reference(job)
        for fn in methods:
            result = fn(job)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == expected, (fn.__name__, job, result, expected)
            held.append((result, expected))

    labels = label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            kind, rules, tokens, source, edits = job
            assert kind == "charge" and source is None
            assert all(type(x) is tuple for x in (job, rules, tokens, edits))
            assert tokens and all(type(d) is int and -255 <= d <= 255 for d in rules)
            assert all(type(i) is int and 0 <= i < len(rules) for i in tokens)
            for change in edits:
                assert type(change) is tuple and all(type(x) is int for x in change)
                pos, code, key = change
                assert 0 <= pos < len(tokens) and 0 <= code < len(rules) and 0 <= key <= 255
            assert len(repr(job)) < 2**20
            compare(job)
            print(seed, name, len(tokens), "events", len(edits), "edits")
    for job in edge_jobs():
        compare(job)
    assert all(result == expected for result, expected in held)

    for events in product((-255, -90, 0, 93, 255), repeat=3):
        delta, low, high = _summary(events)
        for x in range(256):
            y = x
            for step in events:
                y = min(255, max(0, y + step))
            assert min(high, max(low, x + delta)) == y
    print(len(held) // len(methods), "jobs and all short-block checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
