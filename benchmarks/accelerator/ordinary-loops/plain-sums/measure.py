"""Compare a nearby and a distant origin on the same Python function."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from shutil import copyfile
from statistics import median
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_order import BASE, ROOT, NAMES, Accelerator, Earlier, route, load, pair, SEEDS, ORIGINS

METHODS = ("plain","previous","selected")
MODES = ("call","empty","prepared")
SIZES = (8,200000)
BLOCKS = 3
FROZEN = ("_loop_plan.py","_loop_powers.py")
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
PLAIN = START + "print(total(*args))"
ENGINE = START + """from speedups.accelerator import Accelerator
print(Accelerator().run_loop(total,*args))"""
PROGRAMS = (PLAIN,ENGINE,ENGINE)


def sources(old):
    for name in FILES + COMMON + ("_loop_powers.py",):
        folder = BASE / "release041" if old and name in FROZEN else ROOT / "speedups"
        if not old and name == "_loop_plan.py":
            folder = BASE / "release042"
        yield name, folder / name


def digests():
    return [{name:sha256(path.read_bytes()).hexdigest() for name,path in sources(old)}
            for old in (True, False)]


def plan(turn, mode):
    rng = Random(421983 + MODES.index(mode))
    jobs = []
    for key in NAMES:
        for n in (SIZES if mode == "call" else (200000,)):
            for origin in ORIGINS:
                order = []
                for _ in range(BLOCKS):
                    block = [0,1,2]
                    rng.shuffle(block)
                    order.extend(block)
                jobs.append((key,n,origin,order if turn == 1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn == 1 else jobs[::-1]


def encode(args):
    return json.dumps(args,separators=(",",":"),allow_nan=False).encode("ascii")


def task(turn,key,n,origin):
    folder,app = load(key)
    seed = SEEDS[turn-1] + NAMES.index(key)
    args = pair(app,seed,n)[ORIGINS.index(origin)]
    f = app["total"]
    data = encode(args)
    assert tuple(json.loads(data)) == args
    method = route(f,args,{})
    if n == 8:
        assert method == "original"
    elif origin == "near":
        assert method in ("rounded","grid")
    else:
        assert method == "powers"
    answer = f(*args)
    assert type(answer) is int
    assert Earlier().run_loop(f,*args) == answer == Accelerator(verify=True).run_loop(f,*args)
    digest = sha256((folder / "workload.py").read_bytes()).hexdigest()
    tag = [key,seed,n,origin,digest,sha256(data).hexdigest(),method,str(answer)]
    return tag,folder,f,args,data,answer


def command(root, mode, folder, index, data, prime=False):
    lib = root / ("before" if index == 1 else "after")
    cmd = [sys.executable, "-IS" if prime else "-IBS", "-bb", "-X",
           "pycache_prefix=" + str(root / mode), "-c", PROGRAMS[index],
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
    for mode in ("empty","prepared"):
        (root / mode).mkdir()
    for key in NAMES:
        for origin in ORIGINS:
            _, folder, _, _, data, answer = task(3-turn,key,2000,origin)
            for k in range(len(METHODS)):
                _, output = command(root, "prepared", folder, k, data, True)
                assert output == (str(answer)+"\n").encode("ascii")
    for stem,count in (("workload",24),("accelerator",2),("_loop_plan",2),("_loop_powers",2)):
        assert len(list((root/"prepared").rglob(stem+".*.pyc"))) == count,stem


def record(turn, path):
    with TemporaryDirectory() as temp, path.open("x", encoding="ascii") as out:
        root = Path(temp)
        setup(root, turn)
        head = dict(turn=turn, python=platform.python_version(), system=platform.system(),
                    cpu=platform.machine(), sources=digests())
        print(json.dumps(head, separators=(",", ":")), file=out, flush=True)
        for mode in MODES:
            for key, n, origin, order in plan(turn, mode):
                tag,folder,f,args,data,answer = task(turn,key,n,origin)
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
                    else:
                        elapsed, output = command(root, mode, folder, k, data)
                        assert output == expected, (tag, k, output, expected)
                    assert elapsed > 0
                    times.append(elapsed)
                print(json.dumps([mode, tag, times], separators=(",", ":")), file=out, flush=True)
            print("Checked", mode, path.name, flush=True)
        assert not any((root / "empty").rglob("*.pyc"))


def reference(turn):
    return {(k,n,o):task(turn,k,n,o)[0] for k in NAMES for n in SIZES for o in ORIGINS}


def replay(version, turn, expected, folder="measurements"):
    path = HERE / folder / f"origins-{version}-{turn}.jsonl"
    lines = path.read_bytes().splitlines()
    head = json.loads(lines[0])
    assert version in ("313", "315") and head["python"].startswith(f"3.{version[1:]}.")
    assert head["turn"] == turn and head["system"] == "Darwin" and head["cpu"] == "arm64"
    assert head["sources"] == digests() and len(lines) == 193
    rows = {}
    for mode in MODES:
        for key,n,origin,order in plan(turn,mode):
            boundary,tag,times = json.loads(lines[len(rows)+1])
            assert boundary == mode and tag == expected[key,n,origin]
            assert len(times) == len(order) and all(type(t) is int and t > 0 for t in times)
            assert all(order.count(k) == BLOCKS for k in range(3))
            values = {method:median(t for t,j in zip(times,order) if j == k)
                      for k,method in enumerate(METHODS)}
            rows[mode,n,origin,key] = dict(values,route=tag[-2])
    assert len(rows) == 192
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
    record(args.turn, args.dest / f"origins-{version}-{args.turn}.jsonl")
