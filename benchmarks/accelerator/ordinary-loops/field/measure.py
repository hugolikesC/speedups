"""Time first use on new, unconstrained Python tasks, including every fallback."""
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
from check import SEEDS, LENGTHS, NAMES, accelerate, loop_method, load, prepare, encode, prior, previous

METHODS = ("original", "first", "specialist", "previous")
SETTINGS = ("call", "empty", "prepared")
BLOCKS = 3
READERS = ("loops.py", "_loop_plan.py", "_loop_forms.py")
NEW = ("_loop_routes.py", "_loop_totals.py", "_loop_charges.py", "walk.py")
COMMON = ("__init__.py", "formula.py", "_formula_reference.py", "_formula_common.py",
          "_formula_fast.py", "_quartic.py", "paired.py", "_paired.py", "grid.py",
          "_grid.py", "piecewise.py", "rounded.py")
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
PLAIN = "from workload import total"
WRAP = PLAIN + "\nfrom speedups.loops import accelerate\ntotal=accelerate(total)"
PROGRAMS = tuple(PREFIX + body + SUFFIX for body in (PLAIN, WRAP, "from specialist import total", WRAP))


def sources(old):
    for name in READERS + COMMON + (() if old else NEW):
        folder = HERE.parent / "release036" if old and name in READERS else ROOT / "speedups"
        if not old and name in READERS + NEW and name != "walk.py":
            folder = HERE.parent / "release037"
        yield name, folder / name


def digests():
    return [{name: sha256(p.read_bytes()).hexdigest() for name, p in sources(old)}
            for old in (False, True)]


def plan(turn):
    rng = Random(5600299)
    jobs = []
    for name in NAMES:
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
    before = previous(naive, *args)
    expected = naive(*args)
    assert type(expected) is int
    for f in (expert, accelerate(naive), prior(naive)):
        answer = f(*args)
        assert type(answer) is int and answer == expected and raw == encode(args), (turn, name, n)
    return [name, n, source, sha256(raw).hexdigest(), route, before, str(expected)], raw, args, naive, expert


def launch(base, mode, name, k, raw, prime=False):
    src = HERE / ("specialists" if k == 2 else "applications") / name
    library = base / ("old" if k == 3 else "new")
    cmd = [sys.executable, "-IS" if prime else "-IBS", "-bb", "-X",
           "pycache_prefix=" + str(base / mode), "-c", PROGRAMS[k], str(src), str(library)]
    start = perf_counter_ns()
    p = run(cmd, input=raw, stdout=PIPE, stderr=PIPE)
    elapsed = perf_counter_ns() - start
    if p.returncode or p.stderr:
        raise ValueError((name, k, p.stderr))
    return elapsed, p.stdout


def setup(base, turn):
    for old in (False, True):
        folder = base / ("old" if old else "new") / "speedups"
        folder.mkdir(parents=True)
        for name, src in sources(old):
            copyfile(src, folder / name)
    for mode in SETTINGS[1:]:
        (base / mode).mkdir()
    # A separate input on the other seed prepares bytecode only.
    for name in NAMES:
        app, _, _ = load(name)
        args, raw = prepare(app, SEEDS[2-turn], 2000)
        want = (str(app["total"](*args))+"\n").encode("ascii")
        for k in range(len(METHODS)):
            assert launch(base, "prepared", name, k, raw, True)[1] == want
    for module, count in (("workload", 24), ("specialist", 24), ("loops", 2)):
        assert len(list((base / "prepared").rglob(module + ".*.pyc"))) == count, module


def record(turn, path):
    with TemporaryDirectory() as temp, path.open("x", encoding="ascii") as file:
        base = Path(temp)
        setup(base, turn)
        header = dict(turn=turn, seed=SEEDS[turn-1], sources=digests(),
                      host=platform.system(), cpu=platform.machine(), python=platform.python_version())
        print(json.dumps(header), file=file, flush=True)
        for mode in SETTINGS:
            for name, n, order in plan(turn):
                tag, raw, args, naive, expert = task(turn, name, n)
                want = int(tag[-1])
                text = (tag[-1] + "\n").encode("ascii")
                times = []
                for k in order:
                    if mode != "call":
                        elapsed, out = launch(base, mode, name, k, raw)
                        assert out == text, (name, n, k)
                    else:
                        f = expert if k == 2 else naive
                        wrapper = accelerate if k == 1 else prior if k == 3 else None
                        if wrapper is None:
                            start = perf_counter_ns()
                            value = f(*args)
                        else:
                            start = perf_counter_ns()
                            value = wrapper(f)(*args)
                        elapsed = perf_counter_ns() - start
                        assert type(value) is int and value == want and encode(args) == raw, (name, n, k)
                    assert elapsed > 0
                    times.append(elapsed)
                print(json.dumps([mode, tag, times], separators=(",",":")), file=file, flush=True)
            print("Verified", mode, turn, flush=True)
        assert not any((base / "empty").rglob("*.pyc"))


def replay(version, turn):
    data = (HERE / f"measurements/field-{version}-{turn}.jsonl").read_bytes().splitlines()
    header = json.loads(data[0])
    assert header["turn"] == turn and header["seed"] == SEEDS[turn-1] and header["sources"] == digests()
    assert header["cpu"] == "arm64" and header["host"] == "Darwin"
    assert version in ("313", "315") and header["python"].startswith(f"3.{version[1:]}.")
    assert len(data) == 145
    rows = {}
    tags = {}
    for mode in SETTINGS:
        for name, n, order in plan(turn):
            actual, tag, times = json.loads(data[len(rows)+1])
            if (name, n) not in tags:
                tags[name, n] = task(turn, name, n)[0]
            assert actual == mode and tag == tags[name, n]
            assert len(times) == len(order) and all(type(t) is int and t > 0 for t in times)
            row = {METHODS[k]:median(t for t,j in zip(times,order) if j == k) for k in range(len(METHODS))}
            rows[mode, name, n] = dict(row, route=tag[-3], before=tag[-2])
    assert len(rows) == 144
    return header, rows


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=(1,2), required=True)
    parser.add_argument("--dest", type=Path, required=True)
    args = parser.parse_args()
    args.dest.mkdir(exist_ok=True, parents=True)
    version = f"{sys.version_info.major}{sys.version_info.minor}"
    record(args.turn, args.dest / f"field-{version}-{args.turn}.jsonl")
