"""Synthetic applications and deterministic clocks only. No existing recipe is executed."""
import argparse
from collections import Counter
from copy import deepcopy
from itertools import count, permutations
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibration as c
import evidence as e
import experiment as x
import pinned as p
import tables

GOOD = b"""
def label():
    return "fixture"
def inputs(seed):
    return {"local": (b"demo", tuple((seed, i%7) for i in range(8))),
            "turnover": (b"demo", tuple((seed, i) for i in range(8)))}
def score(x):
    return (x%11, True, None, "abc", b"abc")
def direct(payload):
    return tuple(tuple(map(score, frame)) for frame in payload[1])
def integrated(engine, payload):
    op = engine.map(score)
    return tuple(op(frame) for frame in payload[1])
"""
BAD = GOOD.replace(b"return tuple(op(frame)", (
    f"if payload[1][0][0] == {c.HELD[1]}: return ((1,),)*8\n    return tuple(op(frame)").encode())


def reject(fn, *args):
    try:
        fn(*args)
    except (p.Problem, FileExistsError):
        return
    raise AssertionError("invalid evidence accepted")


def synthetic_clock(variant):
    """Model two independent calibration outcomes, with nonconstant readings."""
    current = 0
    yield current
    for sample in range(4):
        for turn in range(4):
            order = ("R", "I") if (sample+turn) % 2 == 0 else ("I", "R")
            for name in order:
                current += 7
                yield current
                price = 100 if name == "R" else 55 if not sample % 2 or variant else 150
                current += price + turn
                yield current
    yield current+47


def controls(factory, tuner):
    assert c.similar((1, "q", b"a"), (1, "q", b"b"))
    assert not c.similar((0, "x"), (False, b"x"))
    assert c.shape(((b"f",),)*8)
    assert c.break_even(30, 20, 5) == 1 and c.break_even(30, 20, 6) == 2
    assert c.break_even(30, 30, 5) is None and c.break_even(29, 30, 5) is None
    assert c.decide([([100]*4, [90]*4)]) == "integrated"
    assert c.decide([([100]*4, [91]*4)]) == "reference"
    assert c.decide([([100]*4, [10]*4), ([100]*4, [120]*4)]) == "integrated"
    assert c.decide([([100]*4, [10]*4), ([100]*4, [121]*4)]) == "reference"
    assert c.name_for({"decisions": [[True, "integrated"]]}, False) == "reference"
    assert x.answer((True,), 1) != x.answer((1,), 1)
    app = p.example("A", GOOD)
    calls = []

    def probe(data):
        calls.append(len(data))
        return c.shape(data)

    selector, receipt = c.fit(app, factory, tuner, c.alternative(app, factory),
                              probe, seeds=(c.TRAIN[0],))
    c.validate(receipt, [True, False])
    assert len(calls) == 2
    selector(c.generated(app, c.HELD[0])["local"])
    assert len(calls) == 3
    for code in p.CODES:
        for seed, profile in x.SAMPLES:
            warm, *rows = x.schedule(code, seed, profile)
            assert Counter(warm) == Counter(x.ARMS)
            assert all(Counter(column) == Counter(x.ARMS) for column in zip(*rows))
            assert Counter(q for seq in rows for q in zip(seq, seq[1:])) == Counter(
                permutations(x.ARMS, 2))


def artificial(factory, tuner, pin, variant):
    def fake_tuner(*args, **options):
        return tuner(*args, **options, clock=synthetic_clock(variant).__next__)

    with patch.object(sys.modules["speedups._tune"], "Tuned", fake_tuner):
        valid = x.attempt("A", GOOD, factory, tuner, clock=count(0, 100000).__next__)
        bad = x.attempt("B", BAD, factory, tuner, clock=count(0, 100000).__next__)
    assert valid["status"] == "ok" and bad["stage"].startswith("held/2/")
    assert valid["jobs"][0]["choices"]["Shape"] == "integrated"
    assert valid["jobs"][1]["choices"]["Shape"] == ("integrated" if variant else "reference")
    assert valid["jobs"][0]["choices"]["Tuned"] == ("integrated" if variant else "reference")
    x.replay("A", valid, GOOD, factory, tuner)
    x.replay("B", bad, BAD, factory, tuner)
    for what in ("log", "cost", "choice", "sample", "order", "timer"):
        row = deepcopy(valid)
        job = row["jobs"][0]
        if what == "log":
            row["fits"]["Shape"]["log"][1][3][0] = 0
        if what == "cost":
            row["fits"]["Tuned"]["fit_ns"] = 1
        if what == "choice":
            job["choices"]["Shape"] = "reference"
        if what == "sample":
            job["info"]["input"] = row["train"][0]["input"]
        if what == "order":
            job["order"][1].reverse()
        if what == "timer":
            job["ns"][0][0] = True
        reject(e.entry, "A", row)

    env = dict(python=e.BUILDS[variant]+".0", machine="x86_64", os="Linux", hash_seed=e.HASH_SEED)
    parts = []
    for i in range(1, e.PARTS+1):
        rows = {}
        for code in e.codes(i):
            row = deepcopy(bad if code == "B" else valid)
            row["fit_order"] = x.training_order(code)
            for job, pair in zip(row["jobs"], x.SAMPLES):
                job["order"] = x.schedule(code, *pair)
                job["ns"] = [[(j or 500)*(1+x.ARMS.index(name)) for name in seq]
                             for j, seq in enumerate(job["order"])]
                assert tables.medians(job) == dict(zip(x.ARMS, (5, 10, 15, 20)))
            rows[code] = row
        parts.append(e.record(pin, env, i, rows))
    reject(e.join, [parts[0], *parts[:-1]], pin)
    return e.join(parts[::-1], pin)


def tests(package):
    if not __debug__ or not sys.dont_write_bytecode:
        raise SystemExit("use -B without -O")
    pin = {"example": "synthetic-only"}
    with p.runtime(package) as (factory, tuner):
        controls(factory, tuner)
        records = [artificial(factory, tuner, pin, variant) for variant in (0, 1)]
    output = "\n".join(tables.report(records, pin))
    assert "98 of 99" in output and "never" in output and "loss" in output
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"fixture.json"
        p.save(path, records[0])
        reject(p.save, path, records[0])
        assert p.wire(p.read(path)) == p.wire(records[0])
        path.write_bytes(path.read_bytes()+b" ")
        reject(p.read, path)
    print("Synthetic calibration, test, negative controls, replay and summaries passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, help="exported speedups directory at the exact pin")
    args = parser.parse_args()
    files = ({p.name: p.read_bytes() for p in args.package.glob("*.py")}
             if args.package else p.snapshot()[0])
    tests(files)
