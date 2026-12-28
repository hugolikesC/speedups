"""Verify the schedule and record checks with scripted clocks and no measurements."""

import argparse
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import permutations
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tables
import paired as p
from paired import e, t


def schedule(meta):
    sequences = [p.sequence(meta, i) for i in range(p.N)]
    t.need(len(set(map(tuple, sequences[::2]))) == 3, "three distinct permutations")
    t.need(all(sequences[i] == sequences[i+1][::-1] for i in (0, 2, 4)), "paired reversal")
    seen = [set() for _ in range(24)]
    for i in range(p.N):
        t.need(Counter(sequences[i]) == Counter(p.flat(meta).keys()), "worker inventory")
        for rank in range(24):
            warm, *block = p.orders(rank, i)
            t.need(Counter(warm) == Counter(p.METHODS) and len(block) == 4, "warmup")
            seen[rank].add(tuple(map(tuple, block)))
            for column in zip(*block, strict=True):
                t.need(Counter(column) == Counter(p.METHODS), "position")
            pairs = [pair for row in block for pair in zip(row, row[1:])]
            t.need(Counter(pairs) == Counter(permutations(p.METHODS, 2)), "neighbors")
    t.need(all(len(v) == p.N for v in seen), "repeated block ordering")


def toy():
    log = []

    class Editor:
        def __init__(self, data, scan, merge):
            log.append("make")
            self.data = data

        def value(self):
            log.append("value")
            return len(self.data)

        def replace(self, a, b, chunk):
            log.append("edit")
            self.data = self.data[:a] + chunk + self.data[b:]
            return len(self.data)

        def __del__(self):
            log.append("release")

    def tick():
        log.append("clock")
        return len(log)

    data = b"A", len, int.__add__, [(1, 1, b"B"), (0, 1, b"X")]
    stamps = [p.original.encode(v) for v in (1, 2, 2)]
    t.need(stamps[0] != p.original.encode(True), "lost type distinction")
    with patch.object(e, "perf_counter_ns", tick):
        row = p.run_one("toy", p.orders(0, 0), data, dict.fromkeys(p.METHODS, Editor), stamps)
    t.need(log == ["clock", "make", "value", "clock", "edit", "edit", "release", "clock"] * 20,
           "clock boundaries")
    t.need(all(v == [[7, 3]] * 4 for v in row["ns"].values()), "clock fields")


def synthetic(meta, version):
    runtime = dict(python=version, machine="mock", os="Mock", hash_seed=t.HASH_SEED)
    workers = []
    for i in range(p.N):
        rows = {}
        for rank, (key, info) in enumerate(sorted(p.flat(meta).items())):
            values = {"Whole": (8, 16, 32, 64, 8, 16)[i], "H": 16, "Blocks": 32, "Control": 8}
            raw = {m: [[v+1, 4], [v-1, 3], [v+3, 4], [v-3, 3]] for m, v in values.items()}
            rows[key] = dict(input=info["input"], output=info["output"], ns=raw,
                             warmup_ns={m: [9000, 9000] for m in p.METHODS}, order=p.orders(rank, i))
        workers.append(dict(index=i, runtime=runtime, identity=t.fingerprint(meta),
                            sequence=p.sequence(meta, i), cases=rows))
    return e.seal(dict(schema=p.SCHEMA, runtime=runtime, protocol=meta, workers=workers))


def negatives(data):
    for kind in ("index", "count", "sequence", "setup", "type", "order", "input", "work", "pick"):
        record = deepcopy(data["record"])
        item = record["workers"][0]
        row = item["cases"][item["sequence"][0]]
        if kind == "index":
            item["index"] = False
        elif kind == "count":
            record["workers"].pop()
        elif kind == "sequence":
            item["sequence"].reverse()
        elif kind == "setup":
            row["ns"]["Blocks"][0][1] = 1000
        elif kind == "type":
            row["warmup_ns"]["H"][0] = True
        elif kind == "order":
            row["order"][3].reverse()
        elif kind == "input":
            row["input"] = "0" * 64
        elif kind == "work":
            group = record["protocol"]["groups"]["project"]
            next(iter(group.values()))["work"]["H"]["scan_calls"] += 1
        else:
            record["protocol"]["choice"]["method"] = "A"
        try:
            p.verify(e.seal(record))
        except ValueError:
            continue
        raise AssertionError(kind)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="also replay the 24 original streams")
    args = parser.parse_args()
    meta = p.protocol()
    schedule(meta)
    toy()
    data = synthetic(meta, "3.13.0")
    record = p.verify(data, args.replay)
    with patch.object(p, "protocol", lambda: meta):
        negatives(data)
        second = p.verify(synthetic(meta, "3.15.0"))
    items = tables.costs(record, "test", 0)
    ratios, wins, ties, losses = tables.score(next(iter(items.values())), "Whole")
    t.need(ratios == [0.5, 1, 2, 4, 0.5, 1] and (wins, ties, losses) == (2, 2, ["1", "5"]),
           "unrounded comparisons")
    gm, sums = tables.aggregates(items, "Whole")
    t.need(sums == ratios and all(abs(a-b) < 1e-12 for a, b in zip(gm, sums)), "paired ratios")
    with redirect_stdout(StringIO()) as buf:
        tables.render([record, second])
    t.need("1, 5" in buf.getvalue() and "source-layout" in buf.getvalue(), "loss table")
    print("Schedules, pinned evidence, artificial clocks, rejection checks and tables passed.")


if __name__ == "__main__":
    main()
