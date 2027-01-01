"""Compare one application of the wrapper with ordinary and tailored code."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from shutil import copyfile
from statistics import median
from subprocess import run, PIPE
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
from check import SEEDS, LENGTHS, NAMES, accelerate, loop_method, load, prepare

METHODS = ("original", "first", "specialist")
SETTINGS = ("call", "launch")
BLOCKS = 3
REV = "8bee4ea5059fa8313fd482064ac32bf92ae781d9"
PREFIX = """import json,sys
sys.path[:0]=sys.argv[1:3]
"""
SUFFIX = """
args=json.loads(sys.stdin.buffer.read())
value=total(*args)
if type(value) is not int:
    raise TypeError("expected a plain integer")
print(value)
"""
PROGRAMS = (
    PREFIX + "from workload import total" + SUFFIX,
    PREFIX + "from workload import total\nfrom speedups.loops import accelerate\ntotal=accelerate(total)" + SUFFIX,
    PREFIX + "from specialist import total" + SUFFIX,
)


def plan(turn):
    rng = Random(262067)
    jobs = []
    for i, name in enumerate(NAMES):
        for n in LENGTHS:
            order = []
            for _ in range(BLOCKS):
                block = list(range(len(METHODS)))
                rng.shuffle(block)
                order.extend(block)
            jobs.append((name, n, order if turn == 1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn == 1 else jobs[::-1]


def task(turn, name, n):
    app, expert, source = load(name)
    args, raw = prepare(app, SEEDS[turn-1], n)
    naive = app["total"]
    route = loop_method(naive, *args)
    expected = naive(*args)
    assert type(expected) is int
    assert expert(*args) == expected == accelerate(naive)(*args)
    return [name, n, source, sha256(raw).hexdigest(), route, str(expected)], raw, args, naive, expert


def launch(folder, name, k, raw, prime=False):
    src = HERE / ("specialists" if k == 2 else "applications") / name
    cmd = [sys.executable, "-IS" if prime else "-IBS", "-bb", "-X",
           "pycache_prefix=" + str(folder), "-c", PROGRAMS[k], str(src), str(folder / "lib")]
    start = perf_counter_ns()
    p = run(cmd, input=raw, stdout=PIPE, stderr=PIPE)
    elapsed = perf_counter_ns() - start
    if p.returncode or p.stderr:
        raise ValueError((name, k, p.stderr))
    return elapsed, p.stdout


def prime(folder, turn):
    # Keep the measured wrapper even if the development package moves on.
    target = folder / "lib" / "speedups"
    target.mkdir(parents=True)
    for module in (ROOT / "speedups").glob("*.py"):
        source = module
        if module.name in ("_loop_plan.py", "loops.py"):
            source = HERE.parent / "release035" / module.name
        copyfile(source, target / module.name)
    # Use other inputs for bytecode preparation. No results reach timed children.
    for name in NAMES:
        app, _, _ = load(name)
        args, raw = prepare(app, SEEDS[2-turn], 2000)
        want = (str(app["total"](*args))+"\n").encode("ascii")
        for k in range(3):
            assert launch(folder, name, k, raw, True)[1] == want
    for module, count in (("workload", 24), ("specialist", 24), ("_loop_plan", 1)):
        assert len(list(folder.rglob(module + ".*.pyc"))) == count, module


def record(turn, path):
    with TemporaryDirectory() as folder, path.open("x", encoding="ascii") as file:
        folder = Path(folder)
        header = dict(turn=turn, seed=SEEDS[turn-1], revision=REV,
                      host=platform.system(), cpu=platform.machine(), python=platform.python_version())
        print(json.dumps(header), file=file, flush=True)
        for mode in SETTINGS:
            if mode == "launch":
                prime(folder, turn)
            for name, n, order in plan(turn):
                tag, raw, args, naive, expert = task(turn, name, n)
                want = int(tag[-1])
                text = (tag[-1] + "\n").encode("ascii")
                times = []
                for k in order:
                    if mode == "launch":
                        elapsed, out = launch(folder, name, k, raw)
                        assert out == text, (name, n, k)
                    else:
                        f = expert if k == 2 else naive
                        start = perf_counter_ns()
                        if k == 1:
                            f = accelerate(naive)
                        value = f(*args)
                        elapsed = perf_counter_ns() - start
                        assert type(value) is int and value == want, (name, n, k)
                    assert elapsed > 0
                    times.append(elapsed)
                print(json.dumps([mode, tag, times], separators=(",",":")), file=file, flush=True)
            print("Verified", mode, turn, flush=True)


def replay(turn):
    data = (HERE / f"measurements/broad-{turn}.jsonl").read_bytes().splitlines()
    header = json.loads(data[0])
    assert header["turn"] == turn and header["seed"] == SEEDS[turn-1] and header["revision"] == REV
    assert header["cpu"] == "arm64" and header["host"] == "Darwin"
    assert header["python"].startswith("3.13." if turn == 1 else "3.15.")
    assert len(data) == 97
    rows = {}
    tags = {}
    for mode in SETTINGS:
        for (name, n, order) in plan(turn):
            actual, tag, times = json.loads(data[len(rows)+1])
            if (name, n) not in tags:
                tags[name, n] = task(turn, name, n)[0]
            assert actual == mode and tag == tags[name, n]
            assert len(times) == len(order) and all(type(t) is int and t > 0 for t in times)
            row = {METHODS[k]:median(t for t,j in zip(times,order) if j == k) for k in range(len(METHODS))}
            rows[mode, name, n] = dict(row, route=tag[-2])
    assert len(rows) == 96
    return header, rows


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("--turn", type=int, choices=(1,2), required=True)
    p.add_argument("--dest", type=Path, required=True)
    args = p.parse_args()
    record(args.turn, args.dest)
