"""Run the same application on dictionaries and JSON files in new Python processes."""
from argparse import ArgumentParser
from hashlib import sha256
from inspect import getsource
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT), str(HERE.parent)]
from speedups.rounded import rounded_sum, rounded_query
import model

GROUPS = {"call": 9, "launch": 3}
SIZES = (8, 200000, 10**15)
METHODS = ("Loop", "Typed", "Source")
RAW = HERE / "measurements"


def digest(raw):
    return sha256(raw).hexdigest()


def scripts(app):
    # Only trusted definitions from this repository go into these scripts.
    start = "import json, sys\n"
    library = "sys.path.insert(0,sys.argv[2])\n"
    read = "with open(sys.argv[1], 'rb') as f:\n    params=json.load(f)\n"
    return {
        "Loop": start + getsource(app.direct) + read + "print(direct(params))\n",
        "Typed": (start + library + "from speedups.rounded import rounded_sum\n"
                  + getsource(app.typed) + read + "print(rounded_sum(*typed(params)))\n"),
        "Source": (start + library + "from speedups.rounded import rounded_query\n"
                   + read + "print(rounded_query(" + repr(app.SOURCE) + ",params))\n"),
    }


def examples():
    for j, key in enumerate(model.NAMES):
        app = model.load("forms", key)
        code = scripts(app)
        seed = 299177 + j
        for size in SIZES:
            params = app.generate(seed, size)
            assert params == app.generate(seed, size)
            args = app.typed(params)
            model.validate(*args)
            assert args[0] == size
            want = model.oracle(*args)
            data = json.dumps(params, separators=(",", ":")).encode("ascii") + b"\n"
            meta = (key, size, seed, digest(data), digest(str(want).encode("ascii")),
                    digest(json.dumps(code, separators=(",", ":")).encode("ascii")))
            yield meta, app, params, data, code, want


def schedule(group, turn, jobs):
    order = list(range(len(jobs)))
    Random(691030).shuffle(order)
    result = []
    for i in order:
        rand = Random(441905+i)
        plan = []
        for _ in range(GROUPS[group]):
            block = list(METHODS if jobs[i][0][1] != 10**15 else METHODS[1:])
            rand.shuffle(block)
            plan.extend(block)
        result.append((i, plan))
    if turn == 2:
        return [(i, plan[::-1]) for i, plan in reversed(result)]
    return result


def calls(job, plan):
    _, app, params, _, _, want = job
    convert = app.typed
    direct = app.direct
    text = app.SOURCE
    values = []
    saved = params.copy()
    for name in plan:
        if name == "Loop":
            before = perf_counter_ns()
            value = direct(params)
        elif name == "Typed":
            before = perf_counter_ns()
            value = rounded_sum(*convert(params))
        else:
            before = perf_counter_ns()
            value = rounded_query(text, params)
        values.append(perf_counter_ns()-before)
        assert type(value) is int and value == want and params == saved
    return values


def launches(job, plan):
    _, app, params, data, code, want = job
    expected = f"{want}\n".encode("ascii")
    values = []
    with TemporaryDirectory() as folder:
        home = Path(folder)
        file = home / "data.json"
        file.write_bytes(data)
        commands = {}
        for name in METHODS:
            script = home / (name + ".py")
            script.write_text(code[name], encoding="utf-8")
            commands[name] = [sys.executable, "-IBS", "-bb", "-X", f"pycache_prefix={home/'blank'}",
                              str(script), str(file), str(ROOT)]
        for name in plan:
            cmd = commands[name]
            before = perf_counter_ns()
            result = run(cmd, stdout=PIPE, stderr=PIPE, timeout=30)
            values.append(perf_counter_ns()-before)
            assert (result.returncode, result.stdout, result.stderr) == (0, expected, b""), (name, result)
        assert not (home/"blank").exists()
    return values


def measure(group, turn, dest):
    jobs = list(examples())
    f = calls if group == "call" else launches
    header = dict(group=group, turn=turn, system=platform.system(), machine=platform.machine(),
                  python=platform.python_version(), blocks=GROUPS[group])
    with dest.open("x", encoding="ascii") as out:
        print(json.dumps(header), file=out)
        for i, plan in schedule(group, turn, jobs):
            times = f(jobs[i], plan)
            assert len(times) == len(plan) and all(ns > 0 for ns in times)
            print(json.dumps([i, jobs[i][0], times], separators=(",", ":")), file=out, flush=True)
    print("Measured", group, turn, flush=True)


def replay(group, turn):
    jobs = list(examples())
    assert len(jobs) == 72
    lines = (RAW / f"{group}-{turn}.jsonl").read_bytes().splitlines()
    meta = json.loads(lines[0])
    assert meta["python"].startswith("3.13." if turn == 1 else "3.15.")
    assert [meta[k] for k in ("group", "turn", "system", "machine", "blocks")] == [
        group, turn, "Darwin", "arm64", GROUPS[group]]
    assert len(lines) == len(jobs)+1
    results = {}
    for (idx, order), line in zip(schedule(group, turn, jobs), lines[1:], strict=True):
        i, spec, times = json.loads(line)
        assert idx == i and tuple(spec) == jobs[i][0] and len(times) == len(order)
        assert all(type(t) is int and t > 0 for t in times)
        by_method = {m: median(t for k, t in zip(order, times) if k == m) for m in set(order)}
        results[spec[0], spec[1]] = by_method
    return results


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("group", choices=GROUPS)
    p.add_argument("--turn", type=int, required=True, choices=(1, 2))
    p.add_argument("--dest", type=Path, required=True)
    opts = p.parse_args()
    measure(opts.group, opts.turn, opts.dest)
