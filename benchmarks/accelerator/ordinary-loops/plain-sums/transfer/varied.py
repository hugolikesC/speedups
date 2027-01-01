"""One new call on varied tasks, retaining attempts and misses."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
import runpy
from random import Random
from shutil import copyfile
from statistics import median
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from measure import FILES, COMMON, PLAIN, ENGINE, encode
from check_order import BASE, ROOT, NAMES, Accelerator, Earlier, route
from release039.loops import loop_method as old_method
from release039.accelerator import Accelerator as Original

METHODS = ("plain","old","previous","selected")
MODES = ("call","empty","prepared")
SIZES = (8,100000)
BLOCKS = 3
SEEDS = (4323419,7534196)
PROGRAMS = (PLAIN,ENGINE,ENGINE,ENGINE)
DATES = ("plain","release039","release041","current")


def sources(index):
    for name in FILES + COMMON + (() if index == 1 else ("_loop_powers.py",)):
        parent = ROOT / "speedups"
        if index == 1 and name in ("_loop_plan.py","accelerator.py","loops.py"):
            parent = BASE / "release039"
        if index == 2 and name in ("_loop_plan.py","_loop_powers.py"):
            parent = BASE / "release041"
        if index == 3 and name == "_loop_plan.py":
            parent = BASE / "release042"
        yield name, parent / name


def digests():
    return [{name:sha256(path.read_bytes()).hexdigest() for name,path in sources(i)}
            for i in (1,2,3)]


def plan(turn, mode):
    rng = Random(23971158 + MODES.index(mode))
    jobs = []
    for key in NAMES:
        for n in (SIZES if mode == "call" else (100000,)):
            order = []
            for _ in range(BLOCKS):
                block = [0,1,2,3]
                rng.shuffle(block)
                order.extend(block)
            jobs.append((key,n,order if turn == 1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn == 1 else jobs[::-1]


def load(key):
    path = HERE / "applications" / key / "workload.py"
    return path,runpy.run_path(str(path))


def arguments(app, seed, n):
    args = app["generate"](seed,n)
    data = encode(args)
    assert type(args) is tuple and len(data) < 4<<20
    assert args == tuple(json.loads(data))
    return args,data


def check():
    count = 0
    for i,key in enumerate(NAMES):
        _,app = load(key)
        for seed in (0,1,*SEEDS):
            for n in (0,1,8,347,1000):
                args,data = arguments(app,seed+i,n)
                assert arguments(app,seed+i,n)[1] == data
                f = app["total"]
                expected = app["check"](*args)
                assert type(expected) is int and encode(args) == data
                route(f,args,{})
                values = (f(*args),Original(verify=True).run_loop(f,*args),
                          Earlier(verify=True).run_loop(f,*args),
                          Accelerator(verify=True).run_loop(f,*args))
                assert all(type(x) is int and x == expected for x in values), (key,seed,n)
                assert encode(args) == data
                count += 1
    assert count == 480
    print("Verified",count,"small jobs in all four implementations",flush=True)


def task(turn,key,n):
    path,app = load(key)
    seed = SEEDS[turn-1] + NAMES.index(key)
    args,data = arguments(app,seed,n)
    assert arguments(app,seed,n)[1] == data
    f = app["total"]
    method = route(f,args,{})
    old = old_method(f,*args)
    answer = f(*args)
    assert type(answer) is int and encode(args) == data
    for engine in (Original(),Earlier(),Accelerator(verify=True)):
        result = engine.run_loop(f,*args)
        assert type(result) is int and result == answer and encode(args) == data
    digest = sha256(path.read_bytes()).hexdigest()
    tag = [key,seed,n,digest,sha256(data).hexdigest(),old,method,str(answer)]
    return tag,path.parent,f,args,data,answer


def command(root, mode, folder, index, data, prime=False):
    lib = root / DATES[index]
    cmd = [sys.executable, "-IS" if prime else "-IBS", "-bb", "-X",
           "pycache_prefix=" + str(root / mode), "-c", PROGRAMS[index],
           str(lib), str(folder)]
    start = perf_counter_ns()
    child = run(cmd, input=data, stdout=PIPE, stderr=PIPE)
    elapsed = perf_counter_ns() - start
    assert child.returncode == 0 and not child.stderr, (folder, index, child.stderr)
    return elapsed, child.stdout


def setup(root, turn):
    for index in (1,2,3):
        package = root / DATES[index] / "speedups"
        package.mkdir(parents=True)
        for name, file in sources(index):
            copyfile(file, package / name)
    for mode in ("empty","prepared"):
        (root / mode).mkdir()
    for key in NAMES:
        _, folder, _, _, data, answer = task(3-turn,key,2000)
        for k in range(len(METHODS)):
            _, output = command(root, "prepared", folder, k, data, True)
            assert output == (str(answer)+"\n").encode("ascii")
    for stem,count in (("workload",24),("accelerator",3)):
        assert len(list((root/"prepared").rglob(stem+".*.pyc"))) == count,stem


def record(turn, path):
    with TemporaryDirectory() as temp, path.open("x", encoding="ascii") as out:
        root = Path(temp)
        setup(root, turn)
        head = dict(turn=turn, python=platform.python_version(), system=platform.system(),
                    cpu=platform.machine(), sources=digests())
        print(json.dumps(head, separators=(",", ":")), file=out, flush=True)
        for mode in MODES:
            for key, n, order in plan(turn, mode):
                tag,folder,f,args,data,answer = task(turn,key,n)
                times = []
                expected = (str(answer)+"\n").encode("ascii")
                for k in order:
                    if mode == "call":
                        if k == 0:
                            start = perf_counter_ns()
                            value = f(*args)
                        elif k == 1:
                            start = perf_counter_ns()
                            value = Original().run_loop(f,*args)
                        elif k == 2:
                            start = perf_counter_ns()
                            value = Earlier().run_loop(f,*args)
                        else:
                            start = perf_counter_ns()
                            value = Accelerator().run_loop(f,*args)
                        elapsed = perf_counter_ns() - start
                        assert type(value) is int and value == answer and encode(args) == data
                    else:
                        elapsed, output = command(root, mode, folder, k, data)
                        assert output == expected, (tag, k, output, expected)
                    assert elapsed > 0
                    times.append(elapsed)
                print(json.dumps([mode, tag, times], separators=(",", ":")), file=out, flush=True)
            print("Checked", mode, path.name, flush=True)
        assert not any((root / "empty").rglob("*.pyc"))


def reference(turn):
    return {(k,n):task(turn,k,n)[0] for k in NAMES for n in SIZES}


def replay(version, turn, expected):
    path = HERE / "measurements" / f"varied-{version}-{turn}.jsonl"
    lines = path.read_bytes().splitlines()
    head = json.loads(lines[0])
    assert version in ("313", "315") and head["python"].startswith(f"3.{version[1:]}.")
    assert head["turn"] == turn and head["system"] == "Darwin" and head["cpu"] == "arm64"
    assert head["sources"] == digests() and len(lines) == 97
    rows = {}
    for mode in MODES:
        for key,n,order in plan(turn,mode):
            boundary,tag,times = json.loads(lines[len(rows)+1])
            assert boundary == mode and tag == expected[key,n]
            assert len(times) == len(order) and all(type(t) is int and t > 0 for t in times)
            assert all(order.count(k) == BLOCKS for k in range(4))
            values = {method:median(t for t,j in zip(times,order) if j == k)
                      for k,method in enumerate(METHODS)}
            rows[mode,n,key] = dict(values,old_method=tag[-3],route=tag[-2])
    assert len(rows) == 96
    return head["python"], rows


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    if sys.argv[1:] == ["--check"]:
        check()
        sys.exit()
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, choices=(1,2), required=True)
    parser.add_argument("--dest", type=Path, required=True)
    args = parser.parse_args()
    args.dest.mkdir(exist_ok=True, parents=True)
    version = f"{sys.version_info.major}{sys.version_info.minor}"
    record(args.turn, args.dest / f"varied-{version}-{args.turn}.jsonl")
