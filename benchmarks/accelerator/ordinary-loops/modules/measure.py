"""Charge for the whole first call in imported and freshly launched modules."""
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
from fixtures import BASE, ROOT, NAMES, SIZES, neighbours, module, arguments
sys.path[:0] = [str(ROOT), str(BASE)]
from release038.loops import accelerate, loop_method
from release037.loops import accelerate as previous, loop_method as before


METHODS = ("plain", "previous", "selected")
BOUNDARIES = ("call", "empty", "prepared")
BLOCKS = 3
N = 200000
FILES = ("__init__.py", "loops.py", "_loop_plan.py", "_loop_forms.py", "_loop_charges.py",
         "_loop_routes.py", "_loop_totals.py", "walk.py", "piecewise.py", "formula.py",
         "_formula_common.py", "_formula_reference.py", "_formula_fast.py", "rounded.py",
         "_quartic.py", "_paired.py", "paired.py", "_grid.py", "grid.py")
START = """import json,sys
sys.path[:0]=sys.argv[1:3]
from target import total
args=json.loads(sys.stdin.buffer.read())
"""
PROGRAMS = (START + "print(total(*args))", START + """from speedups.loops import accelerate
print(accelerate(total)(*args))""")


def sources(old):
    for filename in FILES + (() if old else ("_loop_excerpt.py",)):
        folder = ROOT / "speedups"
        if filename in ("_loop_plan.py", "_loop_excerpt.py", "loops.py"):
            folder = BASE / ("release037" if old else "release038")
        yield filename, folder / filename


def digests():
    return [{name:sha256(path.read_bytes()).hexdigest() for name,path in sources(old)}
            for old in (True, False)]


def plan(turn):
    rng = Random(753671)
    jobs = []
    for i in range(len(NAMES)):
        for size in SIZES:
            order = []
            for _ in range(BLOCKS):
                block = list(range(len(METHODS)))
                rng.shuffle(block)
                order.extend(block)
            jobs.append((i, size, order if turn == 1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn == 1 else jobs[::-1]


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
    for mode in BOUNDARIES[1:]:
        (root / mode).mkdir()
    texts = neighbours()
    tasks = {}
    seen = {}
    for i, size, _ in plan(turn):
        tag, source, target = module(texts, "transfer", i, size, turn)
        name = NAMES[i]
        folder = root / name / size
        folder.mkdir(parents=True)
        path = folder / "target.py"
        path.write_bytes(source)
        f = runpy.run_path(str(path))["total"]
        if name not in seen:
            seen[name] = arguments(name, turn, N), arguments(name, 3-turn, 2000)
        (args, encoded, answer), (_, prime_data, prime_answer) = seen[name]
        old, new = before(f, *args), loop_method(f, *args)
        assert old == new, (tag, old, new)
        assert f(*args) == previous(f)(*args) == accelerate(f)(*args) == answer
        for k in range(3):
            _, output = command(root, "prepared", folder, k, prime_data, True)
            assert output == (str(prime_answer)+"\n").encode("ascii")
        stamp = tag + [N, sha256(encoded).hexdigest(), old, new, str(answer)]
        tasks[i, size] = stamp, folder, f, args, encoded, answer
    assert len(list((root / "prepared").rglob("target.*.pyc"))) == 72
    assert len(list((root / "prepared").rglob("_loop_plan.*.pyc"))) == 2
    assert len(list((root / "prepared").rglob("_loop_excerpt.*.pyc"))) == 1
    return tasks


def record(turn, path):
    with TemporaryDirectory() as temp, path.open("x", encoding="ascii") as out:
        root = Path(temp)
        tasks = setup(root, turn)
        head = dict(turn=turn, python=platform.python_version(), system=platform.system(),
                    cpu=platform.machine(), sources=digests())
        print(json.dumps(head, separators=(",", ":")), file=out, flush=True)
        for mode in BOUNDARIES:
            for i, size, order in plan(turn):
                tag, folder, f, args, data, answer = tasks[i,size]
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
                        assert json.dumps(args, separators=(",", ":")).encode("ascii") == data
                    else:
                        elapsed, output = command(root, mode, folder, k, data)
                        assert output == expected, (tag, k, output, expected)
                    assert elapsed > 0
                    times.append(elapsed)
                print(json.dumps([mode, tag, times], separators=(",", ":")), file=out, flush=True)
            print("Checked", mode, path.name, flush=True)
        assert not any((root / "empty").rglob("*.pyc"))


def reference(turn):
    catalog = neighbours()
    answers = {}
    expected = {}
    for i, size, _ in plan(turn):
        name = NAMES[i]
        meta, _, _ = module(catalog, "transfer", i, size, turn)
        if name not in answers:
            args, encoded, answer = arguments(name, turn, N)
            path = BASE / "routes" / "transfer" / name / "workload.py"
            f = runpy.run_path(str(path))["total"]
            old, new = before(f, *args), loop_method(f, *args)
            assert old == new and previous(f)(*args) == answer == accelerate(f)(*args)
            answers[name] = [N, sha256(encoded).hexdigest(), old, new, str(answer)]
        expected[i, size] = meta + answers[name]
    return expected


def replay(version, turn, expected):
    lines = (HERE / "measurements" / f"modules-{version}-{turn}.jsonl").read_bytes().splitlines()
    head = json.loads(lines[0])
    assert version in ("313", "315") and head["python"].startswith(f"3.{version[1:]}.")
    assert head["turn"] == turn and head["system"] == "Darwin" and head["cpu"] == "arm64"
    assert head["sources"] == digests() and len(lines) == 217
    rows = {}
    for mode in BOUNDARIES:
        for i, size, order in plan(turn):
            boundary, tag, times = json.loads(lines[len(rows)+1])
            assert boundary == mode and tag == expected[i,size]
            assert len(times) == len(order) and all(type(t) is int and t > 0 for t in times)
            values = {m:median(t for t,j in zip(times,order) if j == k) for k,m in enumerate(METHODS)}
            rows[mode,size,NAMES[i]] = dict(values, size=tag[3], position=tag[2], route=tag[-2])
    assert len(rows) == 216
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
    record(args.turn, args.dest / f"modules-{version}-{args.turn}.jsonl")
