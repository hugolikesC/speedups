"""Test the ranking protocol with tiny examples and artificial clock readings."""

from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count, permutations
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as r
import tables

KEY = "toy/2"
SAMPLE = (((4, 9, 9, 2), 2), [((0, 9), (1, -2)), (), ((2, 0), (3, 20))])
EXPECTED = [b"(0, 2)", b"(0, 2)", b"(3, 0)"]
need = r.t.need


def reject(fn, *args):
    try:
        fn(*args)
    except (TypeError, ValueError, KeyError):
        return
    raise AssertionError("accepted altered evidence or an invalid call")


def schedule():
    archive = r.original()
    for panel in r.PANELS:
        for key in archive[panel]["sequence"]:
            warm, *rows = r.orders(key)
            need(tuple(warm) == r.METHODS and len(rows) == 10, "warmup and passes")
            for column in zip(*rows, strict=True):
                need(Counter(column) == Counter(r.METHODS * 2), "position balance")
            pairs = Counter(p for row in rows for p in zip(row, row[1:]))
            need(pairs == Counter(list(permutations(r.METHODS, 2)) * 2), "adjacent balance")


def bounds():
    events = []

    class Probe:
        def __init__(self, spec):
            events.append("make")

        def apply(self, batch):
            events.append("apply")
            return (0, 2)

        def __del__(self):
            events.append("drop")

    def tick():
        events.append("tick")
        return len(events)

    with patch.object(r, "perf_counter_ns", tick):
        r.execute(Probe, True, *SAMPLE, True)
    if sys.implementation.name == "cpython":
        need(events == ["tick", "make", "apply", "tick", "apply", "apply", "drop", "tick"],
             "construction, first answer or release boundary")
    reject(r.execute, Probe, True, ((True,), 1), [()], False)
    reject(r.execute, Probe, True, SAMPLE[0], [((0, 7), (0, 7))], False)
    reject(r.execute, Probe, True, SAMPLE[0], [((0, False),)], False)
    reject(r.execute, Probe, True, SAMPLE[0], [[]], False)

    class Wrong(Probe):
        def apply(self, batch):
            return (False, 2)

    factories = r.factories(None)
    factories["Control"] = Wrong
    reject(r.exercise, KEY, factories, SAMPLE, EXPECTED, False)


def arithmetic():
    series = [[n, 1] for n in (9, 1, 4, 6, 10, 8, 2, 5, 3, 7)]
    row = dict(ns=dict.fromkeys(r.METHODS, series))
    need(tables.medians(row, 0)["TopK"] == 11, "even median")
    need(tables.medians(row, 1)["Best"] == 2, "first reply")
    rows = [{"TopK": 4, "Best": 5, "AP": 3}, {"TopK": 4, "Best": 2, "AP": 4}]
    results = tables.summary(rows, "Best")
    need(results[1] == 7/8 and abs(results[2] - (5/8)**0.5) < 1e-12 and
         results[3:] == (0.5, 1.25, 1, 0, 1), "ratios")
    need(tables.summary(rows, "AP")[-3:] == (0, 1, 1), "strict comparisons")


def evidence():
    ticks = count(0, 7)
    methods = r.factories(None)
    with patch.object(r, "perf_counter_ns", ticks.__next__):
        times = r.exercise(KEY, methods, SAMPLE, EXPECTED, True)
    need(next(ticks) == 11 * 5 * 3 * 7, "three ticks per pass")
    need(all(v == [[14, 7]] * 10 for v in times["ns"].values()), "clock fields")
    r.exercise(KEY, methods, SAMPLE, EXPECTED, False)
    base = {"input": r.bulk.signature(SAMPLE), "output": r.e.answers(EXPECTED, bytes),
            "requests": len(EXPECTED), "detail": {"k": 2}}
    reference = {p: dict(sequence=[KEY], seeds=[2], cases={KEY: base}) for p in r.PANELS}
    panels = deepcopy(reference)
    for p in r.PANELS:
        panels[p]["cases"][KEY] = dict(base, **times)
    data = dict(schema=r.SCHEMA, manifest="test", panels=panels,
                runtime=dict(python="3.13.0", machine="toy", os="Test", hash_seed=r.t.HASH_SEED))
    r.verify(r.e.seal(data), "test", reference)
    for field in ("input", "output", "ns", "warmup_ns", "order", "detail"):
        other = deepcopy(data)
        row = other["panels"]["development"]["cases"][KEY]
        if field == "ns":
            row[field]["AP"][2][0] = True
        elif field == "warmup_ns":
            row[field]["TopK"] = [7, 8]
        elif field == "order":
            row[field][3].reverse()
        else:
            row[field] = None
        reject(r.verify, r.e.seal(other), "test", reference)
    reject(r.verify, r.e.seal(data), "changed", reference)
    with redirect_stdout(StringIO()) as out:
        tables.render("test", [r.e.seal(data)])
    need("Construction through first answer" in out.getvalue() and KEY in out.getvalue(), "report")


def main():
    r.sources()
    with patch.object(r, "perf_counter_ns", side_effect=AssertionError("unexpected clock")), \
            patch.object(r.gc, "collect", lambda *a: 0):
        schedule()
        bounds()
        arithmetic()
        evidence()
    print("Source, schedule, checked calls, synthetic clocks, report and rejection checks passed.")


if __name__ == "__main__":
    main()
