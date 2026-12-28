"""Run python3 -B check.py /path/to/trial.py for the whole-item validator."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
from random import Random
import sys

import workloads


def reference(payload):
    _, initial, edits = payload
    current = list(initial)

    def clear():
        return all(min(accumulate(profile, initial=capacity)) >= 0
                   for capacity, profile in current)

    answers = [clear()]
    for key, value in edits:
        current[key] = value
        answers.append(clear())
    return tuple(answers)


def check_one(trial, payload):
    expected = reference(payload)
    saved = []
    for method in (workloads.special, trial.direct, trial.strong, trial.optimized):
        actual = method(payload)
        assert type(actual) is tuple and all(type(x) is bool for x in actual)
        assert actual == expected, (method.__name__, payload, actual, expected)
        saved.append(actual)
    assert all(answer == expected for answer in saved)
    return expected


def boarding_data(payload):
    kind, initial, edits = payload
    assert type(payload) is tuple and kind == "stock"
    assert type(initial) is tuple and type(edits) is tuple
    assert len(repr(payload)) < 2**20
    assert all(type(e) is tuple and type(e[0]) is int and 0 <= e[0] < len(initial) for e in edits)
    for plan in initial + tuple(v for _, v in edits):
        seats, profile = plan
        assert type(plan) is tuple and type(seats) is int and seats > 0
        assert type(profile) is tuple and len(profile) == 10
        assert all(type(x) is int for x in profile)
        assert sum(profile) == 0 and max(accumulate(profile)) <= 0


def edges(trial):
    check_one(trial, ("stock", (), ()))
    check_one(trial, ("stock", ((0, ()),), ((0, (-1, (2,))), (0, (0, (0,))))))
    full = (6, (-4, -2, 1, 5))
    over = (5, tuple(list(full[1])))
    # Both departures fail. Replacing an untested version does not erase
    # the other departure's failure. Repair, then end with a new blocker.
    sequence = ("stock", (full, full),
                ((0, over), (1, over), (1, full), (1, over), (0, full),
                 (1, full), (1, over), (1, over)))
    assert check_one(trial, sequence) == (True, False, False, False, False,
                                         False, True, False, False)
    check_one(trial, ("stock", (over, over, full),
                      ((2, full), (1, full), (0, full), (2, over), (0, full), (2, full))))


def other_plans(trial, seed):
    # The prefix test also works for signed plans beyond the shuttle example.
    rng = Random(seed)

    def plan():
        return rng.randint(-1, 18), tuple(rng.randint(-5, 6) for _ in range(rng.randrange(12)))

    for _ in range(32):
        initial = tuple(plan() for _ in range(rng.randrange(1, 10)))
        changes = tuple((rng.randrange(len(initial)), plan()) for _ in range(rng.randrange(36)))
        check_one(trial, ("stock", initial, changes))


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 -B check.py /path/to/trial.py")
    spec = spec_from_file_location("validation_trial", sys.argv[1])
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    labels = workloads.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    earlier = {}
    for seed in (1, 2):
        cases = workloads.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workloads.cases(seed)
        for name, payload in cases.items():
            boarding_data(payload)
            replies = check_one(trial, payload)
            assert len(replies) == len(payload[2]) + 1
            if name in earlier:
                assert earlier[name] != payload
            earlier[name] = payload
            print(seed, name, len(replies), "answers,", sum(replies), "feasible")
        other_plans(trial, seed)
    edges(trial)
    print("All implementations returned identical ordered Boolean tuples.")


if __name__ == "__main__":
    main()
