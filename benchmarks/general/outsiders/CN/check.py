"""Compare the complete preview streams with a reviewed trial module."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def exact(reply, reference):
    assert type(reply) is tuple and len(reply) == 2
    plans, state = reply
    assert type(state) is tuple and all(type(x) is int for x in state)
    assert type(plans) is tuple
    for plan in plans:
        assert type(plan) is tuple and all(type(end) is int for end in plan)
    assert reply == reference


def compare(target, payload, known=None):
    reference = target.direct(payload)
    if known is not None:
        exact(reference, known)
    exact(reference, reference)
    assert len(reference[0]) == len(payload[3])
    for method in (target.strong, target.optimized, special):
        got = method(payload)
        exact(got, reference)
    return got, reference


def validate(payload):
    assert type(payload) is tuple and len(repr(payload)) < 2**20
    kind, panels, initial, edits = payload
    assert type(kind) is str and kind == "lines"
    assert type(panels) is tuple and all(type(x) is int and x > 0 for x in panels)
    assert type(initial) is tuple and len(initial) == 7
    assert all(type(x) is int for x in initial)
    assert type(edits) is tuple
    state = list(initial)
    for pair in edits:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is int and 0 <= field < 7 and type(value) is int
        state[field] = value
        assert state[0] in (0, 1, 2) and state[4] in (0, 1, 2)
        assert min(state[5:]) >= 0
        assert max(panels) + max(state[5:]) < min(state[1:4])


def main(path):
    spec = spec_from_file_location("preview_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    labels = label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    first = cases(1)
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            if seed == 2:
                assert payload != first[name]
            validate(payload)
            pair = compare(target, payload)
            assert len(repr(pair[0])) < 2**20
            saved.append(pair)

    settings = (0, 9, 12, 16, 0, 1, 2)
    changes = ((5, 1), (4, 1), (0, 2))
    compare(target, ("lines", (4, 3, 5, 3), settings, changes),
            (((2, 4), (2, 3, 4), (3, 4)), (2, 9, 12, 16, 1, 1, 2)))
    toggles = ((2, 10), (6, 1), (0, 1), (4, 2), (5, 2), (4, 1),
               (4, 1), (1, 9), (0, 0), (4, 0), (0, 1), (4, 2), (0, 0))
    for panels in product((1, 3, 6), repeat=4):
        compare(target, ("lines", panels, settings, toggles))
    for count in (0, 1, 11, 12, 13, 24):
        edits = tuple((1, 10 + j) for j in range(count))
        compare(target, ("lines", (2, 5, 3, 6) * 4, settings, edits))
    for got, reference in saved:
        exact(got, reference)
    print("OK, four generated jobs and 88 extra checks")


if __name__ == "__main__":
    main(sys.argv[1])
