"""Run against a reviewed trial.py supplied on the command line."""

import importlib.util
import sys

from workloads import cases, label, special


def load_trial(path):
    spec = importlib.util.spec_from_file_location("map_trial", path)
    if spec is None or spec.loader is None:
        raise ValueError("Expected a path to a Python module")
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    return trial


def reference(payload):
    """Linear scan of each original layer for each requested zoom."""
    _, layers, zooms = payload
    return tuple(
        tuple(next((rule for rule in layer if rule[0] > zoom), None)
              for layer in layers)
        for zoom in zooms
    )


def exact(value, expected, location):
    if type(value) is not type(expected):
        raise AssertionError((location, type(value), type(expected)))
    if type(expected) is tuple:
        if len(value) != len(expected):
            raise AssertionError((location, len(value), len(expected)))
        for i, (item, target) in enumerate(zip(value, expected)):
            exact(item, target, location + (i,))
    elif value != expected:
        raise AssertionError((location, value, expected))


def compare(trial, payload, name):
    assert type(payload) is tuple and len(payload) == 3
    assert len(repr(payload).encode("ascii")) <= 2**20
    kind, layers, zooms = payload
    assert type(kind) is str and kind == "next"
    assert type(layers) is tuple and type(zooms) is tuple
    assert all(type(z) is int and z >= 0 for z in zooms)
    for layer in layers:
        assert type(layer) is tuple
        assert all(type(r) is tuple and len(r) == 2 and
                   all(type(v) is int and v > 0 for v in r) for r in layer)
        assert all(a[0] <= b[0] for a, b in zip(layer, layer[1:]))

    expected = reference(payload)
    for method in (trial.direct, trial.strong, trial.optimized, special):
        exact(method(payload), expected, (name, method.__name__))


def edges(trial):
    ties = (((5, 7), (5, 9), (12, 3)), ())
    sample = ("next", ties, (4, 5, 12, 5, 0))
    first, last = ((5, 7), None), ((12, 3), None)
    exact(reference(sample), (first, last, (None, None), last, first), ("ties",))
    compare(trial, sample, "equal upper limits")
    compare(trial, ("next", ties, ()), "no views")
    compare(trial, ("next", (), (12, 2, 12)), "no layers")
    compare(trial, ("next", ((),) * 16, (0, 1, 2, 3)), "empty rules")

    # Revisit saved views between forward and backward boundary crossings.
    layers = (((4, 1), (7, 2), (7, 3), (10, 4), (14, 5)),
              ((4, 2), (7, 3), (19, 4)), (), ((8, 1), (15, 5)))
    layers += tuple(((50 + i, i + 1),) for i in range(28))
    views = (0, 1, 3, 5, 3, 7, 4, 6, 8, 1, 9, 10, 13, 16, 20, 19, 18, 42, 40, 12)
    compare(trial, ("next", layers, views), "rewinds")
    shared = (((102, 3), (102, 4), (160, 5)),) * 24
    compare(trial, ("next", shared, (100, 101, 102, 101, 105, 90, 160)), "shared")


def main(path):
    trial = load_trial(path)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    edges(trial)
    first, second = cases(1), cases(2)
    for seed, jobs in ((1, first), (2, second)):
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        exact(tuple(cases(seed).items()), tuple(jobs.items()), (seed, "repeat"))
        for key, job in jobs.items():
            compare(trial, job, (seed, key))
            print(seed, key, len(job[1]), "layers,", len(job[2]), "views")
    assert all(first[k] != second[k] for k in first)
    print("All four implementations agree with the linear reference.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 -B check.py path/to/trial.py")
    main(sys.argv[1])
