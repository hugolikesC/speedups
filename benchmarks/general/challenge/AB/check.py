"""Use python3 -B check.py path/to/trial.py with the reviewed source."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from competitor import competitor


def _same(a, b):
    assert type(a) is type(b), (type(a), type(b))
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            _same(x, y)
    else:
        assert a == b, (a, b)


def _verify(target, job, saved):
    expected = target.direct(job)
    for method in (target.strong, target.optimized, competitor):
        result = method(job)
        _same(result, expected)
    saved.append((result, expected))


def _stress(seed, kind, n):
    rng = Random(seed)
    codes = (-1, 255, 511, -(1 << 63), 0, 256, 1 << 100, -(1 << 144))
    labels = tuple(codes[0] if i < 36 else rng.choice(codes) for i in range(n))
    if kind == "dispatch":
        rows = tuple((n - i, i % 5, i % 3) for i in range(n))
        args = ((0, 0), (3, 1), (-5, 9))
    elif kind == "notify":
        rows = tuple((n - i, i % 16) for i in range(n))
        args = (0, 1, 2, 3, 15)
    else:
        rows = tuple((n - i, 1 + i % 9) for i in range(n))
        args = (1, 8, 300, 7, 1000)
    requests = [((), -1, args[-1])]
    for j in range(48):
        target = rng.choice(codes) if j % 4 else 256 * j + 255
        edits = []
        if n:
            i = rng.randrange(n)
            edits.extend(((i, target), (i, labels[i]), (i, target)))
            edits.extend((rng.randrange(n), rng.choice(codes)) for _ in range(j % 7))
        requests.append((tuple(edits), target, rng.choice(args)))
    requests.extend(((tuple(enumerate(labels)), -1, args[0]), ((), -1, args[-1])))
    return kind, labels, rows, tuple(requests)


def _work(job):
    # Independent counts of discoveries and candidate positions, including
    # low-byte collisions. Generated groups fit the submitted size cutoff.
    _, labels, _, requests = job
    counts = [0] * 256
    for k in labels:
        counts[k & 255] += 1
    targets = {key for _, key, _ in requests}
    return len(targets), sum(counts[key & 255] for key in targets)


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    for seed in (1, 2):
        for label, payload in trial.cases(seed).items():
            _verify(trial, payload, saved)
            print(seed, label, *_work(payload))
        for kind in ("notify", "fill", "dispatch"):
            for n in (0, 1, 32, 33, 64):
                _verify(trial, _stress(seed, kind, n), saved)
    # Equal distances, nonmonotone IDs, and a move back to the original label.
    job = ("dispatch", (4, 4, 4), ((99, 1, 0), (0, -1, 0), (7, 2, 0)),
           (((), 4, (0, 0)), (((0, 5),), 4, (0, 0)),
            (((0, 4),), 4, (0, 0)), ((), 5, (0, 0))))
    _verify(trial, job, saved)
    _same(competitor(job), ((1, 99), (1, 0), (1, 99), None))
    for result, expected in saved:
        _same(result, expected)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1])
