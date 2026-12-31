"""Development only. Compare the fixed submissions on the first 24 schemas."""
import argparse
import hashlib
import json
import os
import platform
import random
import sqlite3
import statistics
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reference as ref
import wire

RUST = ["BT", "BU", "BW", "BY", "CI", "CJ", "CO", "CR"]
SEED = 831331


def digest(data):
    return hashlib.sha256(data).hexdigest()


def specs():
    for size in (32, 2048, 8192):
        for i, app in enumerate(ref.APPS):
            yield (app, size, SEED + 71 * size + i)


def methods():
    return (["py-" + k for k in ref.PYTHON] + ["sql-" + k for k in ref.SQL] +
            ["rs-" + k for k in RUST + ["ENUM"]])


def order(i):
    for turn in range(3):
        row = methods()
        random.Random(SEED + 87 * i + turn).shuffle(row)
        yield from row


def measure(binary, path, args, cmd, target, py, sql):
    family, name = cmd.split("-")
    if family == "rs":
        start = perf_counter_ns()
        result = subprocess.run([binary, name, path], stdout=subprocess.PIPE, check=True, timeout=60)
        elapsed = perf_counter_ns() - start
        assert result.stdout == wire.encode(target), name
    else:
        start = perf_counter_ns()
        if family == "py":
            out = py[name](*args)
        else:
            out = ref.sql_answer(sql[name], *args)
        elapsed = perf_counter_ns() - start
        ref.answer_types(out)
        assert out == target, name
    assert elapsed > 0
    return elapsed


def measure_all(binary, dest):
    meta = {"python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
            "binary": digest(binary.read_bytes())}
    py = {k: ref.load("python", k).solve for k in ref.PYTHON}
    sql = {k: ref.load("sql", k).query for k in ref.SQL}
    with dest.open("x", encoding="ascii") as out, TemporaryDirectory() as tmp:
        print(json.dumps(meta), file=out, flush=True)
        path = Path(tmp)/"input.jt"
        for i, (app, size, seed) in enumerate(specs()):
            args = ref.load("applications", app).generate(seed, size)
            ref.validate(*args)
            raw = wire.pack(*args)
            path.write_bytes(raw)
            target, peak = ref.oracle(*args)
            matches = sum(n for _, n, _ in target)
            assert peak < 2**63 and ref.integer_bound(args[0]) <= 2**120
            assert matches < 5_000_000, (app, matches)
            times = []
            for method in order(i):
                times.append(measure(binary, path, args, method, target, py, sql))
            rec = [app, size, seed, digest(raw), digest(wire.encode(target)), matches, times]
            print(json.dumps(rec, separators=(",",":")), file=out, flush=True)
            print(i+1, app, size, matches, flush=True)


def review(path):
    rows = path.read_bytes().splitlines()
    assert len(rows) == len(list(specs()))+1
    print(json.loads(rows[0]))
    results = {}
    for i, (line, spec) in enumerate(zip(rows[1:], specs())):
        app, size, seed, source, answer, matches, times = json.loads(line)
        assert (app, size, seed) == spec and len(source)==len(answer)==64
        assert len(times)==3*len(methods()) and all(type(t) is int and t>0 for t in times)
        for name in methods():
            values = [t for k,t in zip(order(i),times) if k==name]
            assert len(values)==3
            bucket = results.setdefault(name, {})
            bucket[size] = bucket.get(size,0)+statistics.median(values)
    for kind in ("py-", "sql-", "rs-"):
        rows = [(sum(v.values()), k, list(v.values())) for k,v in results.items() if k.startswith(kind)]
        for total,name,parts in sorted(rows):
            print(name, round(total/1e6,3), *(round(x/1e6,3) for x in parts))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--run", type=Path)
    options = parser.parse_args()
    if options.run:
        measure_all(options.run.resolve(), options.dest)
    review(options.dest)
