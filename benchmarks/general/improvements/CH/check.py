"""Full-response comparisons and a small exhaustive interval-cover check."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

import improved as proposal


def load(name, filename):
    spec = spec_from_file_location(name, filename)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def valid(kind, part):
    if kind == "pages":
        return all(32 <= ord(c) <= 126 for c in part)
    if kind == "audio":
        return all(-32768 <= x <= 32767 for x in part)
    seen = set()
    for person in part:
        if person in seen:
            return False
        seen.add(person)
    return True


def oracle(job):
    kind, initial, edits = job
    state = [valid(kind, value) for value in initial]
    results = [all(state)]
    for i, value in edits:
        state[i] = valid(kind, value)
        results.append(all(state))
    return tuple(results)


def same(label, answer, expected):
    if type(answer) is not tuple or any(type(x) is not bool for x in answer):
        raise AssertionError((label, "wrong result types"))
    if answer != expected:
        first = next((j for j, (a, b) in enumerate(zip(answer, expected))
                      if a != b), min(len(answer), len(expected)))
        raise AssertionError((label, "first difference", first, len(answer), len(expected)))


def counted(impl, job, expected):
    kind, initial, edits = job
    calls = failures = 0

    def test(value):
        nonlocal calls, failures
        calls += 1
        passed = valid(kind, value)
        failures += not passed
        return passed

    same(impl.__name__, impl(test, initial, edits), expected)
    return calls, failures


def exposed_passes(initial, edits, answers):
    """Count distinct versions present in at least one ready snapshot."""
    current = list(range(len(initial)))
    exposed = set(current) if answers[0] else set()
    for t, (i, _) in enumerate(edits):
        current[i] = len(initial) + t
        if answers[t + 1]:
            exposed.update(current)
    return len(exposed)


def minimum_witnesses(job):
    # Explicitly collect the false snapshots proved by each version, then
    # compute the smallest union by considering both choices for each version.
    kind, initial, edits = job
    bad = [not valid(kind, part) for part in initial]
    bad.extend(not valid(kind, part) for _, part in edits)
    masks = [0] * len(bad)
    active = list(range(len(initial)))
    for r in range(len(edits) + 1):
        if r:
            active[edits[r - 1][0]] = len(initial) + r - 1
        for key in active:
            if bad[key]:
                masks[key] |= 1 << r
    costs = {0: 0}
    target = 0
    for mask in masks:
        if mask:
            target |= mask
            for past, cost in tuple(costs.items()):
                combined = past | mask
                costs[combined] = min(costs.get(combined, len(bad) + 1), cost + 1)
    return costs[target]


def tiny():
    samples = ((32767,), (-32769,))
    for n in range(1, 4):
        alphabet = tuple(product(range(n), samples))
        for initial in product(samples, repeat=n):
            for size in range(4):
                for edits in product(alphabet, repeat=size):
                    yield "audio", initial, edits


def edges():
    for kind in ("pages", "roster", "audio"):
        yield kind, (), ()
    yield "pages", ("", " ", "\x7f"), ()
    yield "pages", ("\n",), ((0, ""), (0, "~"), (0, "\x00"), (0, " "))
    yield "pages", ("/", "~"), ((0, "~"), (1, "z" * 400 + "\t"), (0, ""))
    yield "pages", ("", ""), ((1, " " * 90), (0, "\r"), (0, " "), (1, "\x7f"))
    yield "pages", ("".join(map(chr, range(128))), "x" * 100), (
        (0, "".join(map(chr, range(32, 127)))), (1, "\t"), (1, "\t"), (1, ""))
    huge = 10 ** 80
    yield "audio", ((-32768, 32767), (0,)), (
        (0, (-32769, 32767)), (1, (32768,)), (1, (-huge, huge)),
        (0, (-32768,)), (1, (32767,)), (1, (32767,)))
    yield "roster", ((), (huge, 0, -huge), (0,)), (
        (0, (2, 2)), (1, ()), (0, (2,)), (2, (huge, -huge, huge)), (2, ()))
    yield "roster", ((-1, -1),), ((0, ()), (0, (-1,)), (0, (-1, -1)))
    yield "roster", ((0,), (0,), (1,)), tuple(
        (1, (x, x) if x % 4 else ()) for x in range(160))
    yield "audio", ((0,), (1,)), tuple(
        (x % 2, (x,)) for x in range(120))


def examples():
    # An unedited failing middle slot covers the entire history.
    yield "persistent", ("audio", ((32768,), (32769,), (32770,)),
                         tuple((i % 2 * 2, (33000 + i,)) for i in range(100)))
    # Both outside slots always fail. The oldest final versions are costly passes.
    initial = ((32768,),) + tuple((i,) * 200 for i in range(24)) + ((-32769,),)
    yield "old passes", ("audio", initial, ((0, (40000,)), (25, (-40000,))))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Expected the original and rival module paths")
    trial = load("original", sys.argv[1])
    rival = load("rival", sys.argv[2])
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor,
               proposal.improved)
    saved = []
    jobs = replies = 0

    def compare(name, job, save=False):
        nonlocal jobs, replies
        expected = oracle(job)
        for method in methods:
            answer = method(job)
            same((name, method.__name__), answer, expected)
            if save:
                saved.append((name, answer, expected))
            replies += len(answer)
        jobs += 1
        return expected

    def report(name, job):
        expected = compare(name, job, True)
        kind, initial, edits = job
        total = len(initial) + len(edits)
        deferred = counted(trial._deferred, job, expected)[0]
        fifo = counted(rival._stream, job, expected)[0]
        cover, failures = counted(proposal._cover, job, expected)
        # These counts concern the three named cores. Eager flags always
        # check every version. The public dispatchers are compared separately.
        lower_bound = failures + exposed_passes(initial, edits, expected)
        print(name, total, deferred, fifo, cover, failures, lower_bound)

    print("case versions deferred FIFO cover cover_failures certificate_minimum")
    for seed in (1, 2):
        for name, job in trial.cases(seed).items():
            report((seed, name), job)
    for name, job in examples():
        report(name, job)
    for index, job in enumerate(edges()):
        compare(("edge", index), job, True)
    exhaustive = 0
    for job in tiny():
        expected = compare(("tiny", exhaustive), job)
        calls, failures = counted(proposal._cover, job, expected)
        if failures != minimum_witnesses(job) or calls > len(job[1]) + len(job[2]):
            raise AssertionError(("witness count", job, calls, failures))
        exhaustive += 1
    for name, answer, expected in saved:
        same(name, answer, expected)
    print("jobs", jobs, "ordered booleans across five methods", replies,
          "saved replies", len(saved), "exhaustive covers", exhaustive)


if __name__ == "__main__":
    main()
