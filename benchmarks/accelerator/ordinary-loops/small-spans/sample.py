"""Compare direct calls with the release and a short-range preflight."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from runpy import run_path
from statistics import median
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(HERE), str(BASE / "range-lengths"), str(BASE / "plain-sums")]
from check_length import Accelerator, HUGE, NAMES, ROOT, load, route
import check_order
import early

# Several earlier studies have a measure.py. Pin this list by path.
sources = run_path(str(BASE / "range-lengths" / "measure.py"))["sources"]

SEEDS = (39350819, 79431447)
MODES = ("call", "empty", "prepared")
METHODS = ("direct", "release", "trial")
GROUPS = ("span", "near", "far")
SIZES = (8, 384, 385, 200000)
BLOCKS = 3

START = """import json, sys
sys.path[:0] = sys.argv[1:4]
from workload import total
args = json.loads(sys.stdin.buffer.read())
"""
LIBRARY = "from speedups.accelerator import Accelerator\n"
COMMANDS = (START + "print(total(*args))",
            START + LIBRARY + "print(Accelerator().run_loop(total, *args))",
            START + LIBRARY + "from early import attempt\nprint(attempt(Accelerator(), total, *args))")


def digests():
    files = [f for _, f in sources(False)] + [HERE / "early.py", Path(__file__).resolve()]
    return {str(f.relative_to(ROOT)): sha256(f.read_bytes()).hexdigest() for f in files}


def conditions(mode):
    for group in GROUPS if mode == "call" else ("span",):
        for size in SIZES if mode == "call" else (8, 200000):
            yield group, size


def plan(turn, mode):
    rng = Random(187413 + MODES.index(mode))
    jobs = []
    for group, n in conditions(mode):
        for key in NAMES:
            order = []
            for _ in range(BLOCKS):
                m = [0, 1, 2]
                rng.shuffle(m)
                order.extend(m)
            jobs.append((group, n, key, order if turn == 1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn == 1 else jobs[::-1]


def example(group, key, seed, size):
    if group == "span":
        folder, app, _ = load(key)
        args = app["generate"](seed, size)
    else:
        folder, app = check_order.load(key)
        args = app["generate"](seed, size, group == "far")
    assert type(args) is tuple and all(type(x) is int for x in args)
    return folder, app, args


def task(turn, group, size, key):
    seed = SEEDS[turn-1] + NAMES.index(key)
    folder, app, args = example(group, key, seed, size)
    f = app["total"]
    data = json.dumps(args, separators=(",", ":")).encode("ascii")
    assert tuple(json.loads(data)) == args
    route_name = route(f, args, {})
    short = early.tiny(f, args)
    assert not short or route_name == "original"
    want = app["check"](*args)
    assert type(want) is int and size <= 200000 and f(*args) == want
    assert Accelerator(verify=True).run_loop(f, *args) == want
    assert early.attempt(Accelerator(verify=True), f, *args) == want
    files = sha256((folder / "workload.py").read_bytes()).hexdigest()
    tag = [group, size, key, seed, files, sha256(data).hexdigest(), route_name, short, str(want)]
    return tag, folder, f, args, data, want


def launch(root, mode, folder, k, data, prime=False):
    cmd = [sys.executable, "-IS" if prime else "-IBS", "-bb", "-X",
           "pycache_prefix=" + str(root / mode), "-c", COMMANDS[k],
           str(folder), str(ROOT), str(HERE)]
    start = perf_counter_ns()
    p = run(cmd, input=data, stdout=PIPE, stderr=PIPE)
    elapsed = perf_counter_ns() - start
    assert p.returncode == 0 and not p.stderr, (k, folder, p.stderr)
    return elapsed, p.stdout


def setup(root, turn):
    for mode in ("empty", "prepared"):
        (root / mode).mkdir()
    for key in NAMES:
        _, folder, _, _, data, want = task(3-turn, "span", 2000, key)
        for k in range(3):
            _, output = launch(root, "prepared", folder, k, data, True)
            assert output == (str(want) + "\n").encode("ascii")
    for stem, count in (("workload", 24), ("accelerator", 1), ("_loop_plan", 1), ("early", 1)):
        assert len(list((root / "prepared").rglob(stem + ".*.pyc"))) == count, stem


def record(turn, dest):
    with TemporaryDirectory() as temp, dest.open("x", encoding="ascii") as out:
        root = Path(temp)
        header = dict(turn=turn, python=platform.python_version(), system=platform.system(),
                      cpu=platform.machine(), sources=digests())
        print(json.dumps(header, separators=(",", ":")), file=out, flush=True)
        for mode in MODES:
            if mode == "empty":
                setup(root, turn)
            for group, n, key, order in plan(turn, mode):
                tag, folder, f, args, data, want = task(turn, group, n, key)
                times = []
                expected = (str(want) + "\n").encode("ascii")
                for k in order:
                    if mode == "call":
                        if k == 0:
                            start = perf_counter_ns()
                            answer = f(*args)
                        elif k == 1:
                            start = perf_counter_ns()
                            answer = Accelerator().run_loop(f, *args)
                        else:
                            start = perf_counter_ns()
                            answer = early.attempt(Accelerator(), f, *args)
                        elapsed = perf_counter_ns() - start
                        assert type(answer) is int and answer == want
                    else:
                        elapsed, output = launch(root, mode, folder, k, data)
                        assert output == expected, (tag, k, output, expected)
                    assert elapsed > 0
                    times.append(elapsed)
                print(json.dumps([mode, tag, times], separators=(",", ":")), file=out, flush=True)
            print("Checked", mode, dest.name, flush=True)
        assert not any((root / "empty").rglob("*.pyc"))


def reference(turn):
    return {(group, n, key): task(turn, group, n, key)[0]
            for group, n in conditions("call") for key in NAMES}


def replay(version, turn, expected):
    path = HERE / "measurements" / f"spans-{version}-{turn}.jsonl"
    lines = path.read_bytes().splitlines()
    head = json.loads(lines[0])
    assert version in ("313", "315") and head["python"].startswith(f"3.{version[1:]}.")
    assert head["system"] == "Darwin" and head["cpu"] == "arm64" and head["turn"] == turn
    assert head["sources"] == digests() and len(lines) == 385
    rows = {}
    for mode in MODES:
        for group, n, key, order in plan(turn, mode):
            boundary, tag, times = json.loads(lines[len(rows)+1])
            assert boundary == mode and tag == expected[group, n, key]
            assert len(times) == len(order) and all(type(t) is int and t > 0 for t in times)
            assert all(order.count(k) == BLOCKS for k in range(3))
            values = [median(t for t, j in zip(times, order) if j == k) for k in range(3)]
            rows[mode, group, n, key] = values
    assert len(rows) == 384
    return head["python"], rows


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=(1, 2), required=True)
    parser.add_argument("--dest", type=Path, required=True)
    a = parser.parse_args()
    a.dest.mkdir(exist_ok=True, parents=True)
    version = f"{sys.version_info.major}{sys.version_info.minor}"
    record(a.turn, a.dest / f"spans-{version}-{a.turn}.jsonl")
