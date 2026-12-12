"""A post hoc sensitivity check of one JSONEncoder flag in direct apps J through Q."""
import argparse
import gc
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys

SWAP = (b"allow_nan=False", b"allow_nan=False, check_circular=False")
NAMES = ("original", "no_cycles")


def direct(code, name):
    scope = {"__name__": name}
    exec(compile(code, name + "/app.py", "exec"), scope)
    return scope["direct"]


def measure(root):
    sys.path.insert(0, str(root))
    import trial

    t = trial.t
    t.need(os.getenv("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173")
    saved = t.read(root / "py313.json")
    t.need(saved["sources"] == trial.sources(), "published sources changed")
    record = {"python": platform.python_version(), "machine": platform.machine(),
              "hash_seed": t.HASH_SEED, "public_record_sha256": saved["sha256"],
              "script_sha256": t.digest(Path(__file__).read_bytes()), "cases": {}}
    for app in "JKLMNOPQ":
        file = app + "/app.py"
        before = (root / file).read_bytes()
        t.need(t.digest(before) == saved["sources"][file], file)
        t.need(before.count(SWAP[0]) == 1 and b"check_circular" not in before, file)
        after = before.replace(*SWAP)
        factories = (direct(before, app), direct(after, app))
        generate = t.module(root, file).case
        for seed in trial.SEEDS:
            key = f"{app}/{seed}"
            case = generate(seed)
            info = saved["cases"][key]["info"]
            expected = trial.audit.validate(case)
            t.need(t.digest(b"".join(expected)) == info["output_sha256"], "oracle")
            order = [0, 1] * 4
            Random(int(t.digest(key.encode())[:16], 16)).shuffle(order)
            rows = []
            gc.collect()
            for first in [0] + order:
                times = {}
                for i in (first, 1 - first):
                    gc.collect(0)
                    ns, replies = trial.timed("Hand", None, case, factories[i])
                    trial.match(replies, expected, key)
                    t.need(trial.signature(case) == info["input_sha256"], key)
                    times[NAMES[i]] = ns
                    del replies
                rows.append({"first": NAMES[first], "ns": times})
            record["cases"][key] = rows[1:]
    print(json.dumps(record, separators=(",", ":")))


def report(path):
    record = json.loads(path.read_bytes())
    print(record["python"], "whole streams, milliseconds, summed per-stream medians")
    totals = [0.0, 0.0]
    wins = 0
    for app in "JKLMNOPQ":
        pairs = [[median(row["ns"][name][1] for row in rows) / 1e6 for name in NAMES]
                 for key, rows in record["cases"].items() if key.startswith(app + "/")]
        a, b = map(sum, zip(*pairs))
        print(f"{app}  original {a:7.3f}  no_cycles {b:7.3f}  original/no_cycles {a/b:.3f}")
        totals[0] += a
        totals[1] += b
        wins += sum(x > y for x, y in pairs)
    a, b = totals
    print(f"All original {a:.3f}  no_cycles {b:.3f}  original/no_cycles {a/b:.3f}  no_cycles wins {wins}/16")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--measure", type=Path, help="path to the published benchmarks/pipeline")
    mode.add_argument("--report", type=Path, nargs="+", help="show one or more local raw files")
    args = parser.parse_args()
    if args.measure:
        measure(args.measure.resolve())
    else:
        for path in args.report:
            report(path)
