"""Compare the specialists and a full recomputation on a reviewed trial.py."""

import importlib.util
from pathlib import Path
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def recompute(job):
    _, groups, original, edits = job
    table = bytearray(original)

    def render():
        response = bytearray()
        for group in groups:
            total = sum(map(table.__getitem__, group))
            whole, remainder = divmod(total, len(group))
            response.append(whole + (2 * remainder >= len(group)))
        return bytes(response)

    answers = [render()]
    for code, value in edits:
        table[code] = value
        answers.append(render())
    return tuple(answers)


def validate(job):
    assert type(job) is tuple and len(job) == 4
    name, groups, table, edits = job
    assert type(name) is str and name == "image"
    assert type(groups) is tuple and groups
    assert all(type(g) is bytes and g for g in groups)
    assert type(table) is bytes and len(table) == 256
    assert type(edits) is tuple
    for edit in edits:
        assert type(edit) is tuple and len(edit) == 2
        assert all(type(n) is int and 0 <= n <= 255 for n in edit)
    assert len(repr(job).encode("ascii")) <= 1 << 20


def edges():
    identity = bytes(range(256))
    groups = (bytes([0, 255]), bytes([0, 0, 255]), bytes([0, 255, 255]), bytes([255]))
    yield "no edits", ("image", groups, identity, ())
    yield "ends and absent", ("image", groups, identity,
                               ((255, 255), (42, 5), (255, 0), (0, 255),
                                (255, 255), (42, 42), (0, 0)))
    # Several small changes to one item must retain the rounding remainder.
    repeated = (bytes([2, 2, 2, 8]), bytes([8, 8, 2]), bytes([2, 2, 2, 8]))
    yield "fractional", ("image", repeated, bytes(256),
                         tuple((8, i) for i in (1, 2, 3, 4, 5, 6, 6, 5, 1, 0)))
    # Revisit both present and absent entries after a broad catalog update.
    edits = tuple((i, i + 1) for i in range(40)) + ((0, 0), (17, 1), (33, 200), (0, 9))
    mixed = (bytes(range(0, 256, 3)), bytes([0, 33, 33, 255]))
    yield "broad", ("image", mixed, bytes(256), edits)


def main(path):
    target = load("tested_trial", path)
    app = load("local_workloads", Path(__file__).with_name("workloads.py"))
    methods = (app.special, target.direct, target.strong, target.optimized)
    labels = app.label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)

    saved = []

    def compare(name, job):
        validate(job)
        expected = recompute(job)
        if name == "no edits":
            assert expected == (bytes([128, 85, 170, 255]),)
        count = len(job[-1])
        stops = sorted({0, 1, count // 2, count - 1, 32, 33, count})
        for n in stops:
            if not 0 <= n <= count:
                continue
            payload = (*job[:3], job[3][:n])
            for method in methods:
                received = method(payload)
                where = (name, n, method.__name__)
                assert type(received) is tuple and len(received) == n + 1, where
                assert all(type(row) is bytes for row in received), where
                assert received == expected[:n + 1], where
                if n == count:
                    saved.append((received, expected))

    first, second = app.cases(1), app.cases(2)
    for seed, jobs in ((1, first), (2, second)):
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == app.cases(seed)
        for name, job in jobs.items():
            assert first[name] != second[name]
            compare((name, seed), job)
    for name, job in edges():
        compare(name, job)
    assert all(received == expected for received, expected in saved)
    print("OK, both seeds and four edge cases agree on all checked prefixes.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python3 -B check.py path/to/trial.py with assertions enabled")
    main(sys.argv[1])
