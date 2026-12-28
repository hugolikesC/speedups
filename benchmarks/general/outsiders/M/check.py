"""Check complete scores against physical contact counts and a trusted trial."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


local = load("rail_workloads", Path(__file__).with_name("workloads.py"))


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def compare(target, payload):
    kind, rail, shape, starts = payload
    require(type(payload) is tuple and type(kind) is str and kind == "cost", "job type")
    for values in (rail, shape, starts):
        require(type(values) is tuple and all(type(x) is int for x in values), "integer samples")
    require(0 < len(shape) <= len(rail) and
            all(0 <= s <= len(rail) - len(shape) for s in starts), "bounds")
    if set(rail + shape) <= {0, 1}:
        blocked = {p for p, x in enumerate(rail) if x}
        pads = [j for j, x in enumerate(shape) if x]
        expected = tuple(sum(s + j in blocked for j in pads) for s in starts)
    else:
        expected = tuple(sum(rail[s + j] * v for j, v in enumerate(shape)) for s in starts)
    for fn in (target.direct, target.strong, target.optimized, local.special):
        result = fn(payload)
        require(type(result) is tuple and all(type(x) is int for x in result) and result == expected,
                (fn.__name__, len(rail), len(shape), starts))
    return expected


def extra():
    yield "cost", (1,), (1,), ()
    yield "cost", (0, 1, 0), (1,), (1,)
    yield "cost", (1, 0, 0, 1), (1, 0, 1), (1, 0)
    yield "cost", (1, 1, 0, 1, 0), (1, 0, 1), (1, 2, 0, 1)
    yield "cost", (0, 1) * 32, (0,) * 14, tuple(range(51))
    yield "cost", (1,) * 280, (1,) * 255, tuple(reversed(range(26)))
    yield "cost", (1,) * 280, (1,) * 256, tuple(range(25))
    yield "cost", (1,) + (0,) * 340 + (1,), (1,) + (0,) * 340 + (1,), (0,) * 24
    yield "cost", tuple(range(-48, 48)), (2, -3, 0, 5) * 8, tuple(range(65))
    yield "cost", (0, 2, 1, 7) * 24, (1, 0) * 13, (70, 1, 0, 70) * 10
    yield "cost", (1 << 80, -3) * 48, (1, 0) * 16, tuple(range(65))


def main(path):
    trial = load("reviewed_scores", path)
    names = local.label()
    require(type(names) is tuple and len(names) == 2 and names[0] != names[1] and
            all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names), "labels")
    previous = {}
    for seed in (1, 2):
        jobs = local.cases(seed)
        require(type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse"), "case order")
        for name, payload in jobs.items():
            _, rail, shape, starts = payload
            require(set(rail) == set(shape) == {0, 1}, "binary rail")
            require(sorted(starts) == list(range(len(rail) - len(shape) + 1)), "placements")
            require(starts == tuple(sorted(sorted(starts), key=lambda s: abs(s - starts[0]))),
                    "distance ordering")
            expected = compare(trial, payload)
            require(expected != previous.get(name), "seed variation")
            previous[name] = expected
            require(len(repr(payload)) < 2**20 and len(repr(expected)) < 2**20, "size")
            print(seed, name, len(rail), "slots,", len(shape), "span,", sum(shape),
                  "contacts,", len(starts), "scores")
        require(jobs == local.cases(seed), "repeatability")
        for name in reversed(jobs):
            require(local.special(jobs[name]) == previous[name], "independent replay")
    tests = tuple(extra())
    for job in tests:
        compare(trial, job)
    require(local.special(tests[3]) == (2, 0, 1, 2), "worked example")
    print(len(tests), "additional cases and all generated scores passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/trial.py")
    main(sys.argv[1])
