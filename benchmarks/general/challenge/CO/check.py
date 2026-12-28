"""Run python3 -B check.py PATH_TO_TRIAL_PY after reviewing the target."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from competitor import competitor


def run(trial, payload):
    expected = trial.direct(payload)
    assert type(expected) is tuple and len(expected) == len(payload[1])
    assert all(type(value) is int for value in expected)
    for method in (trial.strong, trial.optimized, competitor):
        result = method(payload)
        assert type(result) is tuple and len(result) == len(expected)
        for i, (answer, reference) in enumerate(zip(result, expected)):
            assert type(answer) is int and answer == reference, (
                method.__name__, payload[0], i, payload[1][i], answer, reference
            )
    return result, expected


def stress(kind, limit, codes):
    # All starts on every 0-, 1-, 2- and 3-event history.
    for n in range(4):
        for events in product(range(codes + 1), repeat=n):
            data = bytes(events)
            for s in range(limit + 1):
                yield s, data

    for n in (15, 16, 17, 31, 32, 33, 63, 64, 65, 95, 96, 97, 193):
        for s in range(limit + 1):
            data = bytes((1 + s % codes,)) * n
            yield s, data
            for k in (0, 1, 16, 32, 64, 95, 96):
                if k < n:
                    yield s, data[:n-k-1] + b"\0" + data[n-k:]

    if kind == "stock":
        for a, b in product(range(1, 7), repeat=2):
            group = bytes((a, (a + 2) % 6 + 1, b, (b + 2) % 6 + 1))
            paired = group * 24
            for s in range(13):
                yield s, paired
                yield s, bytes((s % 7,)) + paired
                yield s, paired[:40] + b"\0\0" + paired[42:]
                yield s, paired[:5] + b"\x03" + paired[6:]
    for seed in (1, 2):
        draw = Random(seed).random
        for _ in range(160):
            n = int(draw() * 400)
            stream = bytearray(1 + int(codes * draw()) for _ in range(n))
            if n and draw() < 0.5:
                stream[int(draw() * n)] = 0
            yield int(draw() * (limit + 1)), bytes(stream)


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            saved.append(run(trial, payload))
            kind, histories = payload
            run(trial, (kind, histories[::-1]))
            print(seed, name, len(histories), sum(len(d) for _, d in histories))
    for kind, limit, codes in (("stock", 12, 6), ("wrap", 24, 12), ("sensor", 15, 16)):
        run(trial, (kind, ()))
        group = []
        total = 0
        for item in stress(kind, limit, codes):
            group.append(item)
            total += 1
            if len(group) == 512:
                run(trial, (kind, tuple(group)))
                group.clear()
        run(trial, (kind, tuple(group)))
        print(kind, total, "additional histories")
    for result, reference in saved:
        assert result == reference
    print("Ordered values, exact types and saved replies passed.")


if __name__ == "__main__":
    main(sys.argv[1])
