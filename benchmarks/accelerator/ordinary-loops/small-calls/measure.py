"""Charge for a newly created engine and one call, including declined analyses."""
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
from check_short import BASE, ROOT, NAMES, Accelerator, _short, _plan, previous
from release039.accelerator import Accelerator as Earlier

METHODS = ("plain", "previous", "selected")
GROUPS = {
    "expressions": "expressions/applications", "remainders": "remainders/applications",
    "routes": "routes/applications", "transfer": "routes/transfer",
    "combined": "combinations/applications", "earlier": "field/applications",
    "new": "combinations/fresh",
}
MODES = ("call", "empty", "prepared")
BLOCKS = 3
SEEDS = (7103151,8049557)
LAUNCH = {"combined":8,"new":64}
FROZEN = ("loops.py","accelerator.py","_loop_plan.py")
COMMON = ("_loop_series.py", "_series_totals.py", "_clock_totals.py")
FILES = ("accelerator.py", "__init__.py", "loops.py", "_loop_plan.py", "_loop_forms.py", "_loop_charges.py",
         "_loop_routes.py", "_loop_totals.py", "walk.py", "_loop_excerpt.py", "piecewise.py", "formula.py",
         "_formula_common.py", "_formula_reference.py", "_formula_fast.py", "rounded.py",
         "_quartic.py", "_paired.py", "paired.py", "_grid.py", "grid.py")
START = """import json,sys
sys.path[:0]=sys.argv[1:3]
from workload import total
args=json.loads(sys.stdin.buffer.read())
"""
PROGRAMS = (START + "print(total(*args))", START + """from speedups.accelerator import Accelerator
print(Accelerator().run_loop(total,*args))""")


def sources(old):
    for name in FILES + COMMON:
        release = "release039" if old else "release040"
        folder = BASE / release if name in FROZEN else ROOT / "speedups"
        yield name, folder / name


def digests():
    return [{name:sha256(path.read_bytes()).hexdigest() for name,path in sources(old)}
            for old in (True, False)]


def plan(turn, mode):
    rng = Random(2910012+MODES.index(mode))
    jobs = []
    for group in GROUPS if mode == "call" else LAUNCH:
        for name in NAMES:
            for n in ((8,100000) if mode == "call" else (LAUNCH[group],)):
                order = []
                for _ in range(BLOCKS):
                    block = list(range(len(METHODS)))
                    rng.shuffle(block)
                    order.extend(block)
                jobs.append((group,name,n,order if turn == 1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn == 1 else jobs[::-1]


def encode(args):
    return json.dumps(args,separators=(",",":"),allow_nan=False).encode("ascii")


def task(turn, group, name, n):
    path = BASE / GROUPS[group] / name / "workload.py"
    app = runpy.run_path(str(path))
    seed = SEEDS[turn-1]+NAMES.index(name)
    params = (seed,n,4 if n == 8 else 17) if group == "expressions" else (seed,n)
    args = app["generate"](*params)
    data = encode(args)
    assert type(args) is tuple and len(data) <= 4 << 20 and tuple(json.loads(data)) == args
    f = app["total"]
    old = previous(f,*args)
    plan = _plan(f,args,{})
    request = plan.prepare(f,args,{}) if plan is not None else None
    selected = request[0] if request is not None else "original"
    assert old == selected, (group,name,n,old,selected)
    names = f.__code__.co_names
    if "range" not in names or set(names).difference(("range","sum","len","divmod","min")):
        action = "unrelated"
    else:
        action = "short" if _short(f,args,{}) else "read"
    assert action == "read" or old == "original"
    answer = f(*args)
    assert type(answer) is int and encode(args) == data
    for engine in (Earlier(), Accelerator()):
        got = engine.run_loop(f,*args)
        assert type(got) is int and got == answer and encode(args) == data
    tag = [group,name,seed,n,sha256(path.read_bytes()).hexdigest(),sha256(data).hexdigest(),
           old,selected,str(answer),action]
    return tag,path.parent,f,args,data,answer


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
    for group in LAUNCH:
        for name in NAMES:
            _, folder, _, _, data, answer = task(3-turn,group,name,2000)
            for k in range(len(METHODS)):
                _, output = command(root, "prepared", folder, k, data, True)
                assert output == (str(answer)+"\n").encode("ascii")
    for stem,count in (("workload",48),("accelerator",2),("_loop_plan",2)):
        assert len(list((root/"prepared").rglob(stem+".*.pyc"))) == count,stem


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
                            value = Earlier().run_loop(f,*args)
                        else:
                            start = perf_counter_ns()
                            value = Accelerator().run_loop(f,*args)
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
    return {(g,k,n):task(turn,g,k,n)[0]
            for mode in ("call","empty") for g,k,n,_ in plan(turn,mode)}


def replay(version, turn, expected):
    lines = (HERE / "measurements" / f"short-{version}-{turn}.jsonl").read_bytes().splitlines()
    head = json.loads(lines[0])
    assert version in ("313", "315") and head["python"].startswith(f"3.{version[1:]}.")
    assert head["turn"] == turn and head["system"] == "Darwin" and head["cpu"] == "arm64"
    assert head["sources"] == digests() and len(lines) == 433
    rows = {}
    actions = {}
    for mode in MODES:
        for group, name, n, order in plan(turn, mode):
            boundary, tag, times = json.loads(lines[len(rows)+1])
            truth = expected[group,name,n]
            assert boundary == mode and tag[:-1] == truth[:-1]
            action = tag[-1]
            assert action in ("short","read","unrelated")
            assert action == actions.setdefault((group,name,n),action)
            # CPython 3.14+ can encode small integers outside co_consts.
            # Verify the exact early decision on the corresponding runtime.
            if sys.version_info[:2] == (3,int(version[1:])):
                assert action == truth[-1], (group,name,n,action,truth[-1])
            assert (action == "unrelated") == (truth[-1] == "unrelated")
            assert action == "read" or tag[-3] == "original"
            assert len(times) == len(order) and all(type(t) is int and t > 0 for t in times)
            values = {m:median(t for t,j in zip(times,order) if j == k) for k,m in enumerate(METHODS)}
            rows[mode,group,n,name] = dict(values, action=action, route=tag[-3])
    assert len(rows) == 432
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
    record(args.turn, args.dest / f"short-{version}-{args.turn}.jsonl")
