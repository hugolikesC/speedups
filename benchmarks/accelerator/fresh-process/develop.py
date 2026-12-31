"""Exploratory timings for selecting controls. Every call starts a new child."""
from pathlib import Path
from time import perf_counter_ns
from tempfile import TemporaryDirectory
from hashlib import sha256
import sys
import json
import argparse
import random
import subprocess
import statistics

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import direct
import wire
import roster
from check import same


def fixture(kind, code, seed, n, q):
    gen = roster.get("applications", kind, code)
    d, requests = gen(seed, n, q)
    if len(d) != n or len(requests) != q:
        raise ValueError((kind, code, n, q))
    encoded = wire.encode(kind, d, requests)
    if not same(wire.decode(encoded), (kind, d, requests)):
        raise ValueError("wire mismatch")
    return encoded, wire.output(kind, direct.SOLVE[kind](d, requests))


def run_job(argv, expected, timeout=45):
    start = perf_counter_ns()
    child = subprocess.run(argv, capture_output=True, cwd=HERE, timeout=timeout)
    elapsed = perf_counter_ns()-start
    if child.returncode or child.stdout != expected:
        raise ValueError((argv[1:], child.returncode, child.stderr[:200],
                          len(expected), len(child.stdout)))
    return elapsed


def measure(args):
    if args.runs <= 0:
        raise ValueError("use at least one run")
    suite = [args.kind] if args.kind else sorted(roster.APPS)
    out = dict(runtime=sys.version.split()[0] if args.binary is None else "native", jobs=[])
    with TemporaryDirectory() as tmp:
        f = Path(tmp) / "job.sb"
        for kind in suite:
            n, q = (1584, 780) if kind == "reach" else (4912, 640)
            n, q = (args.n or n), (args.q or q)
            if args.binary:
                methods = args.modes.split(",")
                command = [str(args.binary.resolve())]
            else:
                methods = ["direct"] + roster.PYTHON[kind]
                command = [sys.executable, "-IBS", "run.py"]
            for index, app in enumerate(roster.APPS[kind]):
                seed = 41813 + index
                raw, expected = fixture(kind, app, seed, n, q)
                f.write_bytes(raw)
                rows = []
                for rep in range(args.runs):
                    order = methods.copy()
                    random.Random(33*rep+seed).shuffle(order)
                    rows.append({k: run_job([*command, k, str(f)], expected) for k in order})
                out["jobs"].append(dict(kind=kind, app=app, seed=seed, n=n, q=q,
                                         input=sha256(raw).hexdigest(), answer=sha256(expected).hexdigest(),
                                         trials=rows))
                ms = {k:round(statistics.median(row[k] for row in rows)/1e6, 2) for k in methods}
                print(kind, app, ms, flush=True)
    with args.record.open("x") as dst:
        json.dump(out, dst, indent=1)
        dst.write("\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path)
    p.add_argument("--kind", choices=tuple(roster.APPS))
    p.add_argument("--binary", type=Path)
    p.add_argument("--modes", default="0,1,2,3,4,5")
    p.add_argument("--n", type=int)
    p.add_argument("--q", type=int)
    p.add_argument("--runs", type=int, default=3)
    measure(p.parse_args())
