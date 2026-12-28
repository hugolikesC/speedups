"""Independent results, immutable data constraints and prefix regressions."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random


def _load():
    spec = spec_from_file_location("trial_under_test", Path(__file__).with_name("trial.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _valid(value, depth=0):
    if type(value) is tuple:
        assert depth < 12
        for item in value:
            _valid(item, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bytes, bool, type(None))


def _expected(name, value, choice):
    if name == "pack":
        return value // choice, value % choice
    if name == "count":
        return sum(code == choice for code in value)
    if len(value) > choice:
        return value[:choice - 3] + "..."
    return value


def _verify(trial, payload):
    _valid(payload)
    before = repr(payload)
    assert len(before) < 2**20
    name, records, requests = payload
    expected = tuple(tuple(_expected(name, value, settings[g]) for g, value in records[:n])
                     for settings, n in requests)
    assert len(repr(expected)) < 2**20
    saved = []
    for method in (trial.optimized, trial.strong, trial.direct, trial.optimized):
        result = method(payload)
        _valid(result)
        assert result == expected
        assert repr(payload) == before
        saved.append(result)
    assert all(reply == expected for reply in saved)


def _edges(trial):
    _verify(trial, ("pack", (), ()))
    _verify(trial, ("count", (), (((), 0),)))
    # A shorter replacement leaves an old tail in the physical buffer.
    # Also cover skipped profiles, repeated cold profiles and unused settings.
    rows = ((3, 0), (1, 6), (3, 100), (3, 15), (1, 41), (3, 13))
    a, b, c = (1, 2, 3, 4), (1, 2, 3, 5), (3, 7, 4, 9)
    _verify(trial, ("pack", rows, ((a, 6), (b, 1), (b, 2), (b, 6), (c, 4),
                                  (c, 4), (a, 0), (a, 2), (a, 6), (b, 5))))
    _verify(trial, ("title", ((0, ""), (0, "abc"), (0, "abcd")),
                    (((3,), 3), ((12,), 2), ((3,), 1), ((12,), 3))))
    _verify(trial, ("count", ((0, b""), (0, b"\xff\x00\xff")),
                    (((255,), 2), ((0,), 2), ((255,), 2))))


def _random(trial, seed):
    draw = Random(seed).random
    for name in ("pack", "title", "count"):
        for size in (1, 7, 53):
            rows = []
            for i in range(size):
                value = int(draw() * 300)
                if name == "title":
                    value = ("s" + str(i)) * (value % 9)
                elif name == "count":
                    value = bytes(int(draw() * 12) for _ in range(value % 30))
                rows.append((int(draw() * 5), value))
            queries = tuple((tuple(3 + int(draw() * 9) for _ in range(5)),
                             int(draw() * (size + 1))) for _ in range(80))
            _verify(trial, (name, tuple(rows), queries))


def main():
    trial = _load()
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    _edges(trial)
    first = trial.cases(1)
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        for key, payload in cases.items():
            if seed == 2:
                assert first[key] != payload
            _verify(trial, payload)
        _random(trial, seed)
    print("All four jobs, edge cases and generated prefix checks passed.")


if __name__ == "__main__":
    main()
