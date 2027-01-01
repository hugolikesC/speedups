"""Measure useful shortcuts and rejected calls on three separate collections."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
import runpy
from shutil import copyfile
from statistics import median
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_series import BASE, ROOT, NAMES, SEEDS, arguments, accelerate, loop_method
from release038.loops import accelerate as previous, loop_method as before


METHODS = ("plain", "previous", "selected")
GROUPS = ("applications", "field", "fresh")
MODES = ("call", "empty", "prepared")
BLOCKS = 3
LENGTHS = {"applications": (8, 200000), "field": (64, 100000), "fresh": (64, 100000)}
FROZEN = ("loops.py", "_loop_plan.py", "_loop_excerpt.py")
EXTRA = ("_loop_series.py", "_series_totals.py", "_clock_totals.py")
FILES = ("__init__.py", "loops.py", "_loop_plan.py", "_loop_forms.py", "_loop_charges.py",
         "_loop_routes.py", "_loop_totals.py", "walk.py", "_loop_excerpt.py", "piecewise.py", "formula.py",
         "_formula_common.py", "_formula_reference.py", "_formula_fast.py", "rounded.py",
         "_quartic.py", "_paired.py", "paired.py", "_grid.py", "grid.py")
START = """import json,sys
sys.path[:0]=sys.argv[1:3]
from workload import total
args=json.loads(sys.stdin.buffer.read())
"""
PROGRAMS = (START + "print(total(*args))", START + """from speedups.loops import accelerate
print(accelerate(total)(*args))""")


def sources(old):
    for name in FILES + (() if old else EXTRA):
        folder = BASE / "release038" if old and name in FROZEN else ROOT / "speedups"
        if not old and name in ("loops.py","_loop_plan.py"):
            folder = BASE / "release039"
        yield name, folder / name


def digests():
    return [{name:sha256(path.read_bytes()).hexdigest() for name,path in sources(old)}
            for old in (True, False)]


def plan(turn, mode):
    rng = Random(684923 + MODES.index(mode))
    jobs = []
    for group in GROUPS if mode == "call" else ("applications",):
        for name in NAMES:
            for n in LENGTHS[group]:
                order = []
                for _ in range(BLOCKS):
                    block = list(range(len(METHODS)))
                    rng.shuffle(block)
                    order.extend(block)
                jobs.append((group, name, n, order if turn == 1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn == 1 else jobs[::-1]


def encode(args):
    return json.dumps(args, separators=(",", ":"), allow_nan=False).encode("ascii")


def task(turn, group, name, n):
    path = ((BASE / "field" / "applications" if group == "field" else HERE / group)
            / name / "workload.py")
    app = runpy.run_path(str(path))
    seed = SEEDS[turn-1] + (NAMES.index(name) if group == "applications" else 0)
    args = arguments(app, seed, n)
    data = encode(args)
    f = app["total"]
    old, new = before(f, *args), loop_method(f, *args)
    answer = f(*args)
    assert type(answer) is int and encode(args) == data
    for fn in (previous(f), accelerate(f)):
        got = fn(*args)
        assert type(got) is int and got == answer and encode(args) == data
    if group == "applications":
        reference = runpy.run_path(str(path.with_name("specialist.py")))["total"]
        assert reference(*args) == answer and encode(args) == data
    if n <= 64:
        assert app["check"](*args) == answer and encode(args) == data
    stamp = [group, name, seed, n, sha256(path.read_bytes()).hexdigest(),
             sha256(data).hexdigest(), old, new, str(answer)]
    return stamp, path.parent, f, args, data, answer


def command(root, mode, folder, index, data, prime=False):
    lib = root / ("before" if index == 1 else "after")
    cmd = [sys.executable, "-IS" if prime else "-IBS", "-bb", "-X",
           "pycache_prefix=" + str(root / mode), "-c", PROGRAMS[int(index != 0)],
           str(lib), str(folder)]
    start = perf_counter_ns()
    child = run(cmd, input=data, stdout=PIPE, stderr=PIPE)
    elapsed = perf_counter_ns() - start
    assert child.returncode == 0 and not child.stderr, (folder, index, child.stderr)
    return elapsed, child.stdout


def setup(root, turn):
    for old in (True, False):
        package = root / ("before" if old else "after") / "speedups"
        package.mkdir(parents=True)
        for name, file in sources(old):
            copyfile(file, package / name)
    for mode in MODES[1:]:
        (root / mode).mkdir()
    for name in NAMES:
        _, folder, _, _, data, answer = task(3-turn, "applications", name, 2000)
        for k in range(len(METHODS)):
            _, output = command(root, "prepared", folder, k, data, True)
            assert output == (str(answer)+"\n").encode("ascii")
    assert len(list((root / "prepared").rglob("workload.*.pyc"))) == 24
    assert len(list((root / "prepared").rglob("_loop_plan.*.pyc"))) == 2
    assert len(list((root / "prepared").rglob("_loop_series.*.pyc"))) == 1
    assert len(list((root / "prepared").rglob("_series_totals.*.pyc"))) == 1


def record(turn, path):
    with TemporaryDirectory() as temp, path.open("x", encoding="ascii") as out:
        root = Path(temp)
        setup(root, turn)
        head = dict(turn=turn, python=platform.python_version(), system=platform.system(),
                    cpu=platform.machine(), sources=digests())
        print(json.dumps(head, separators=(",", ":")), file=out, flush=True)
        for mode in MODES:
            for group, name, n, order in plan(turn, mode):
                tag, folder, f, args, data, answer = task(turn, group, name, n)
                times = []
                expected = (str(answer)+"\n").encode("ascii")
                for k in order:
                    if mode == "call":
                        if k == 0:
                            start = perf_counter_ns()
                            value = f(*args)
                        elif k == 1:
                            start = perf_counter_ns()
                            value = previous(f)(*args)
                        else:
                            start = perf_counter_ns()
                            value = accelerate(f)(*args)
                        elapsed = perf_counter_ns() - start
                        assert type(value) is int and value == answer
                        assert encode(args) == data
                    else:
                        elapsed, output = command(root, mode, folder, k, data)
                        assert output == expected, (tag, k, output, expected)
                    assert elapsed > 0
                    times.append(elapsed)
                print(json.dumps([mode, tag, times], separators=(",", ":")), file=out, flush=True)
            print("Checked", mode, path.name, flush=True)
        assert not any((root / "empty").rglob("*.pyc"))


def reference(turn):
    return {(group,name,n):task(turn,group,name,n)[0]
            for group,name,n,_ in plan(turn, "call")}


def replay(version, turn, expected):
    lines = (HERE / "measurements" / f"series-{version}-{turn}.jsonl").read_bytes().splitlines()
    head = json.loads(lines[0])
    assert version in ("313", "315") and head["python"].startswith(f"3.{version[1:]}.")
    assert head["turn"] == turn and head["system"] == "Darwin" and head["cpu"] == "arm64"
    assert head["sources"] == digests() and len(lines) == 241
    rows = {}
    for mode in MODES:
        for group, name, n, order in plan(turn, mode):
            boundary, tag, times = json.loads(lines[len(rows)+1])
            assert boundary == mode and tag == expected[group,name,n]
            assert len(times) == len(order) and all(type(t) is int and t > 0 for t in times)
            values = {m:median(t for t,j in zip(times,order) if j == k) for k,m in enumerate(METHODS)}
            rows[mode,group,n,name] = dict(values, before=tag[-3], route=tag[-2])
    assert len(rows) == 240
    return head["python"], rows


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=(1,2), required=True)
    parser.add_argument("--dest", type=Path, required=True)
    args = parser.parse_args()
    args.dest.mkdir(exist_ok=True, parents=True)
    version = f"{sys.version_info.major}{sys.version_info.minor}"
    record(args.turn, args.dest / f"series-{version}-{args.turn}.jsonl")
