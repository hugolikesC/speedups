"""Contract, differential and cursor checks for trial.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path


def load():
    spec = spec_from_file_location("selection_trial", Path(__file__).with_name("trial.py"))
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    return trial


def valid(value, depth=0):
    t = type(value)
    if t is tuple:
        return depth < 12 and all(valid(v, depth + 1) for v in value)
    if t is int:
        return value.bit_length() <= 256
    if t is str:
        return value.isascii()
    return t in (bytes, bool) or value is None


def reference(payload):
    op, column, data, queries = payload
    if op == "line":
        start = 0
        lines = []
        for i, code in enumerate(column):
            if code == 10:
                lines.append(column[start:i])
                start = i + 1
        lines.append(column[start:])
        return tuple(lines[i] if i < len(lines) else None for i in queries)
    out = []
    for key, a, b in queries:
        matches = [row for name, row in zip(column, data) if name == key]
        if op == "gap":
            out.append(matches[b] - matches[a] if b < len(matches) else None)
        else:
            out.append(tuple(matches[a:None if b is None else a + b]))
    return tuple(out)


def verify(trial, payload):
    assert valid(payload) and len(repr(payload)) < 2**20
    wanted = reference(payload)
    assert valid(wanted) and len(repr(wanted)) < 2**20
    saved = []
    for method in (trial.optimized, trial.strong, trial.direct, trial.optimized):
        result = method(payload)
        assert valid(result) and result == wanted, method.__name__
        saved.append(result)
    return saved, wanted


def edge_cases(trial):
    for text in (b"", b"\n", b"\n\n", b"a\nb\n", b"x\r\ny", b"\xff\x00"):
        verify(trial, ("line", text, None, (0, 1, 2, 20, 0, 2**100)))
    for n in range(6):
        for labels in product(range(2), repeat=n):
            ticks = tuple(i * i for i in range(n))
            gaps = ((0, 0, 0), (0, 0, 2), (1, 1, 2), (1, 0, 0), (255, 0, 1))
            verify(trial, ("gap", bytes(labels), ticks, gaps))
            jobs = tuple((i, i % 2) for i in range(n))
            pages = ((0, 0, 1), (0, 1, None), (1, 0, 0), (1, 0, 10),
                     (0, 0, None), (0, 2**100, 2), (1, 0, 1))
            verify(trial, ("page", labels, jobs, pages))
    for op, column, data in (("line", b"", None), ("gap", b"", ()), ("page", (), ())):
        verify(trial, (op, column, data, ()))


def promotion(trial):
    # Four complete searches spend the budget. Read old keys before and
    # after a fresh label forces promotion, including a missing label.
    for column in (bytes((0, 1, 0, 2, 1, 0)), (0, 1, 0, 2, 1, 0)):
        through = trial._prefix(column)
        for value, need in ((0, 1), (1, 7), (0, 7), (3, 9), (4, 9),
                            (1, 1), (3, 1), (2, 4), (4, 1), (0, 2), (5, 1)):
            want = [i for i, name in enumerate(column) if name == value]
            assert list(through(value, need)[:need]) == want[:need]
    names = ("x", "y", "x", "z")
    rows = ((2,), (2,), (4,), (5,))
    requests = tuple((k, 0, None) for k in ("x", "y", "a", "b", "z", "x", "q"))
    verify(trial, ("page", names, rows, requests))


def main():
    trial = load()
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and 0 < len(s) <= 80 and s.isascii() for s in labels)
    samples = []
    saved = []
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        for payload in jobs.values():
            saved.append(verify(trial, payload))
        assert jobs == trial.cases(seed)
        samples.append(jobs)
    assert all(samples[0][name] != samples[1][name] for name in samples[0])
    edge_cases(trial)
    promotion(trial)
    assert all(reply == expected for replies, expected in saved for reply in replies)
    print("All jobs, cursor transitions, edge cases and saved replies passed.")


if __name__ == "__main__":
    main()
