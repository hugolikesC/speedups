"""Measure exact full JSON bytes from versioned snapshots."""
from __future__ import annotations

import json
from pathlib import Path
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sequence_trials as trials

base = trials.module(HERE, "direct.py")
DIRECT = {"Direct": base.Direct, "Bound": base.Bound}
SEEDS = {"development": (650287,), "test": (710239, 412937)}
BLOCKS = 2


def signature(sample):
    # Preserve insertion order and lone surrogates, even where ASCII JSON
    # would conflate a non-BMP character with an explicit surrogate pair.
    raw = json.dumps(sample, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return trials.digest(raw.encode("utf-8", "surrogatepass"))


def timed(build, sample):
    start = perf_counter_ns()
    obj = build()
    replies = [obj.encode(table, values) for table, values in sample]
    del obj
    return perf_counter_ns() - start, replies


def compare(outputs, expected, where):
    trials.need(all(type(r) is bytes for r in outputs) and outputs == expected, (where, "bytes"))


def prepare(sample, builds):
    expected = trials.module(HERE, "H/audit.py").validate_workload(sample)
    entries = reused = repeats = aliases = 0
    previous = {}
    for table, _ in sample:
        entries += len(table)
        reused += sum(previous.get(k) == v for k, v in table.items())
        repeats += int(previous == table)
        aliases += len(table) - len(set(table.values()))
        previous = table
    info = dict(input_sha256=signature(sample), output_sha256=trials.digest(b"".join(expected)),
                bytes=sum(map(len, expected)), frames=len(sample), rows=entries,
                reused_rows=reused, duplicate_ids=aliases, identical_frames=repeats)
    return info, expected


if __name__ == "__main__":
    trials.main(sys.modules[__name__])
