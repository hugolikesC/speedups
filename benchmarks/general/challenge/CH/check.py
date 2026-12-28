"""Run python3 -B check.py path/to/trial.py to compare complete replies."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from competitor import competitor, _stream


def valid(kind, part):
    if kind == "pages":
        return all(32 <= ord(c) <= 126 for c in part)
    if kind == "audio":
        return all(-32768 <= x <= 32767 for x in part)
    ordered = sorted(part)
    return all(a != b for a, b in zip(ordered, ordered[1:]))


def oracle(payload):
    kind, initial, edits = payload
    flags = [valid(kind, part) for part in initial]
    answers = [all(flags)]
    for i, value in edits:
        flags[i] = valid(kind, value)
        answers.append(all(flags))
    return tuple(answers)


def exact(result, expected):
    assert type(result) is tuple
    assert all(type(x) is bool for x in result)
    assert result == expected


def compare(payload, trial):
    want = oracle(payload)
    for fn in (trial.direct, trial.strong, trial.optimized):
        exact(fn(payload), want)
    result = competitor(payload)
    exact(result, want)
    return result, want


def count(driver, payload, want):
    kind, initial, edits = payload
    calls = 0

    def observe(value):
        nonlocal calls
        calls += 1
        return valid(kind, value)

    exact(driver(observe, initial, edits), want)
    return calls


def extra(trial):
    pairs = (("pages", "", "\x7f"),
             ("pages", "a" * 80, "b" * 45 + "\t"),
             ("audio", (-32768, 0, 32767), (-32769, 32768)),
             ("roster", (-1, 0, 2**200), (0, -1, 0)))
    for kind, good, bad in pairs:
        compare((kind, (), ()), trial)
        for initial in product((good, bad), repeat=3):
            choices = tuple(product(range(3), (good, bad)))
            for path in product(choices, repeat=3):
                compare((kind, initial, path), trial)
        path = ((1, bad), (2, bad), (1, good), (0, bad), (0, good),
                (1, bad), (2, good), (1, good), (1, good))
        compare((kind, (bad, good, good), path), trial)
    compare(("audio", ((32768,),), ((0, (32767,)), (0, (-32769,)))), trial)
    compare(("roster", ((),), ((0, (5,)), (0, (5, 5)), (0, ()))), trial)
    for n in (31, 32, 33):
        compare(("pages", ("x" * n, ""), ((0, "\0"), (1, "x" * 200),
                                         (0, "ok"), (1, " \x7f"))), trial)


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    print("seed case replies ready eager_tests submitted_tests competitor_tests")
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for name, payload in jobs.items():
            result, want = compare(payload, trial)
            saved.append((result, want))
            kind, initial, edits = payload
            eager = len(initial) + len(edits)
            submitted = count(trial._deferred, payload, want)
            short = kind == "pages" and all(len(x) <= 32 for x in initial)
            own = eager if short else count(_stream, payload, want)
            assert submitted <= eager and own <= eager
            print(seed, name, len(want), sum(want), eager, submitted, own)
    extra(trial)
    for result, want in saved:
        exact(result, want)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1])
