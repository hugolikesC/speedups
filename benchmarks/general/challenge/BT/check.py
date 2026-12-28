"""Compare a reviewed trial.py path with the standalone competitor."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from competitor import competitor


def exact(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            exact(x, y)
    else:
        assert a == b


def compare(module, payload):
    snapshot = repr(payload)
    expected = module.direct(payload)
    answer = competitor(payload)
    exact(answer, expected)
    exact(module.strong(payload), expected)
    exact(module.optimized(payload), expected)
    exact(competitor(payload), answer)
    assert repr(payload) == snapshot
    return answer, expected


def extra(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    palette = [(0, 256, 255), (7, 8, 0), (0, 256, 0)]
    for _ in range(9):
        start = pick(256)
        span = 1 + pick(256 - start)
        palette.append((start, start + span, pick(span)))
    redirects = ((0, 0), (255, 0), (0, 1), (1, 0), (1, 2), (2, 255),
                 (0, 255), (2, 2), (1, 255), (255, 1))
    for kind, rules in (("palette", tuple(palette)), ("transfer", redirects),
                        ("charge", (-255, -230, -1, 0, 1, 77, 201, 255))):
        for n in (1, 2, 3, 5, 11, 16, 37, 65):
            source = (b"" if n == 2 else bytes(range(256))) if kind == "palette" else None
            tokens = tuple(pick(len(rules)) for _ in range(n))
            yield kind, rules, tokens, source, ()
            positions = [0, 0, n - 1, n - 1, 0] + list(reversed(range(n)))
            positions += [pick(n) for _ in range(40)]
            edits = []
            for p in positions:
                key = None if kind == "palette" else (0, 1, 2, 255, pick(256))[pick(5)]
                edits.append((p, pick(len(rules)), key))
            yield kind, rules, tokens, source, tuple(edits)

    # Coalesce all 256 loads, then split and rejoin the resulting masks.
    rules = tuple((i, 255) for i in range(256))
    yield ("transfer", rules, tuple(range(256)), None,
           ((255, 255, 255), (0, 255, 0), (0, 0, 255), (5, 255, 5), (5, 5, 5)))


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    history = []
    for seed in (1, 2):
        jobs = module.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for job in jobs.values():
            history.append(compare(module, job))
        for job in extra(seed):
            history.append(compare(module, job))
    del module
    for actual, expected in history:
        exact(actual, expected)
    print("Exact results and retained answers passed for", len(history), "jobs.")


if __name__ == "__main__":
    main(argv[1])
