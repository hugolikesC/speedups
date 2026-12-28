"""Exercise real serialization and dispatch with deliberately artificial clock values."""
import argparse
from collections import Counter
from copy import deepcopy
from itertools import count, permutations
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import tables
from trial import ARMS, need


def reject(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except (ValueError, FileExistsError):
        return
    raise AssertionError("invalid evidence accepted")


def simulated(prices):
    tick = 0
    yield tick
    for i, alternative in enumerate(prices):
        for turn in range(4):
            pair = (100, alternative) if (i+turn) % 2 == 0 else (alternative, 100)
            for ns in pair:
                tick += 11
                yield tick
                tick += ns
                yield tick
    yield tick+50


def fixture(files):
    pin = d.manifest(d.hashes(files))
    with d.runtime(files) as (factory, tuner):
        records = {}
        for case in d.CASES:
            index = count()

            class Controlled(tuner):
                def __init__(self, *args, **kwargs):
                    n = next(index)
                    costs = {"headers": [180, 190], "sensor": [140, 40, 180, 50],
                             "pricing": [70, 90] if not n % 2 else [40, 121]}
                    clock = simulated(costs[case.name]).__next__
                    super().__init__(*args, clock=clock, **kwargs)

            with patch.object(sys.modules["speedups._tune"], "Tuned", Controlled):
                row = d.t.run(case, factory, tuner, clock=count(0, 100_000).__next__)
            records[case.name] = row
            d.t.run(case, factory, tuner, replay=row)
            for job in row["jobs"]:
                warm, *rounds = job["order"]
                assert Counter(warm) == Counter(ARMS)
                assert all(Counter(column) == Counter(ARMS) for column in zip(*rounds))
                pairs = Counter(pair for seq in rounds for pair in zip(seq, seq[1:]))
                assert pairs == Counter(permutations(ARMS, 2))
                assert tables.medians(job) == [200000, 200000, 400000, 400000]

        assert records["headers"]["initial"]["choices"] == [[None, "reference"]]
        assert records["sensor"]["initial"]["choices"] == [
            ["packet", "reference"], ["block", "accelerated"]]
        assert records["pricing"]["initial"]["choices"] == [[None, "accelerated"]]
        assert records["pricing"]["jobs"][0]["rows"][0]["retune"]["choices"] == [[None, "reference"]]

        def forbidden(item):
            raise AssertionError("restore executed an implementation")

        raw = records["pricing"]["profile"].encode("ascii")
        rev = d.CASES[-1].revision
        mapping = {"accelerated": forbidden}
        plan = factory().restore(forbidden, mapping, raw, revision=rev)
        assert plan.name_for(()) == "accelerated" and plan.profile(rev) == raw
        reject(factory().restore, forbidden, mapping, raw, revision=rev+"-changed")
        reject(factory().restore, forbidden, mapping, raw+b" ", revision=rev)

    a, b = [dict(lock=d.stamp(pin), rows=records,
                 runtime=dict(system="Linux", machine="x86_64", python=py, seed=d.HASH))
            for py in ("3.13.0", "3.15.0")]
    assert "never" in "\n".join(tables.report([a, b], pin))
    assert tables.payback(40, 30, 5) == 1 and tables.payback(40, 30, 6) == 2
    assert tables.payback(41, 41, 1) == "never"
    for damage in ("profile", "log", "order", "timer", "release"):
        bad = deepcopy(a)
        row = bad["rows"]["sensor"]
        job = row["jobs"][0]
        if damage == "profile":
            row["profile"] += " "
        if damage == "log":
            job["rows"][1]["retune"]["log"][1][3][0] = 0
        if damage == "order":
            job["order"][1].reverse()
        if damage == "timer":
            job["rows"][1]["ns"][0] = True
        if damage == "release":
            job["rows"][1]["release"]["Reload"] = -1
        reject(d.validate, bad, pin)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"mock.json"
        d.save(path, a)
        reject(d.save, path, a)
        need(d.read(path) == a, "different round trip")
    return pin, [a, b]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    need(__debug__ and sys.dont_write_bytecode, "use -B without -O")
    fixture(d.sources(args.source))
    print("Synthetic choices, capture, restore, fresh fits, replay and negative checks passed.")
