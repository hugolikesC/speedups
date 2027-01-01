"""Time a checked first calculation separately from a fresh process."""
from argparse import ArgumentParser
import ast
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
sys.path.insert(0, str(HERE.parent))
from examples import NAMES, load, read, checked
from speedups.formula import sum_formula, _apply

SIZES = ("small","medium","large")
LENGTHS = (8,200000,1000000)
GRIDS = ((3,4),(640,480),(1600,1200))
MODES = {"call":7,"empty":3,"prepared":3}
METHODS = ("public","reference","loop","ready")
FILES = ("__init__.py","formula.py","_formula_fast.py","_formula_common.py","_formula_reference.py",
         "paired.py","_paired.py","rounded.py","piecewise.py","_quartic.py","grid.py","_grid.py")

READ = """import json,sys
sys.path.insert(0, sys.argv[1])
source,params = json.loads(sys.stdin.buffer.read())
"""
CHILDREN = (
    READ+"""from speedups.formula import sum_formula
print(sum_formula(source,params))
""", READ+"""from speedups.formula import _apply
from speedups._formula_reference import read
print(_apply(read(source,params)))
""", READ+"""from ordinary import direct
print(direct(params))
""")


def reference(source,params):
    return _apply(read(source,params))


def control_source(key):
    # Keep only functions the loop uses and their necessary imports.
    tree = ast.parse((HERE.parent/"transfer"/key/"workload.py").read_text())
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    live = {"direct"}
    while True:
        names = {x.id for name in live for x in ast.walk(functions[name]) if isinstance(x,ast.Name)}
        extra = set(functions).intersection(names) - live
        if not extra:
            break
        live.update(extra)
    out = []
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            node.names = [k for k in node.names if (k.asname or k.name) in names]
            if node.names:
                out.append(node)
        if isinstance(node, ast.FunctionDef) and node.name in live:
            out.append(node)
    return "\n\n".join(ast.unparse(item) for item in out)+"\n"


def inputs():
    for i,key in enumerate(NAMES):
        app = load("transfer",key)
        seed = 4844441+i
        grid = "h" in app["generate"](seed,3,4)[1]
        for j,size in enumerate(SIZES):
            w,h = GRIDS[j] if grid else (LENGTHS[j],1)
            source,params = app["generate"](seed,w,h)
            args = (source,params)
            req = read(*args)
            assert grid == (req[0]=="grid")
            want = checked(req)
            assert _apply(req)==want
            data = json.dumps(args,separators=(",",":")).encode("ascii")
            tag = [key,size,req[0],sha256(data).hexdigest(),str(want)]
            yield tag,app["direct"],args,data,want


def plan(turn):
    rng = Random(998217)
    samples = list(inputs())
    for mode, count in MODES.items():
        tasks = []
        for tag, direct, args, data, want in samples:
            order = []
            for _ in range(count):
                pair = [0,1,2,3] if mode=="call" else [0,1,2]
                rng.shuffle(pair)
                order.extend(pair)
            tasks.append(([mode,*tag], order if turn == 1 else order[::-1], direct, args, data, want))
        rng.shuffle(tasks)
        yield from tasks if turn == 1 else tasks[::-1]


def setup(base):
    folder = base/"formula"/"speedups"
    folder.mkdir(parents=True)
    root = HERE.parents[3]/"speedups"
    for name in FILES:
        copyfile(root/name, folder/name)
    for i, key in enumerate(NAMES):
        path = base/f"loop{i:02}"
        path.mkdir()
        (path/"ordinary.py").write_text(control_source(key), encoding="utf-8")
    for name in ("empty", "prepared"):
        (base/name).mkdir()
    commands = {}
    for mode in ("empty", "prepared"):
        for i, key in enumerate(NAMES):
            prefix = ["-bb", "-X", "pycache_prefix="+str(base/mode), "-c"]
            for k, entry in enumerate(("formula", "formula", f"loop{i:02}")):
                commands[mode,key,k] = [sys.executable, "-IBS", *prefix, CHILDREN[k], str(base/entry)]
    # Use separate writes for preparation. Also check the specialized loop
    # accepts the JSON representation directly, before collecting any times.
    for (key, size, kind, _, _), direct, args, data, want in inputs():
        if size != "small":
            continue
        for k in (0,1,2):
            cmd = commands["prepared",key,k].copy()
            cmd[1] = "-IS"
            out = run(cmd, input=data, check=True, stdout=PIPE, stderr=PIPE)
            assert out.stdout == (str(want)+"\n").encode("ascii") and not out.stderr
    assert len(list((base/"prepared").rglob("ordinary.*.pyc"))) == 24
    assert len(list((base/"prepared").rglob("formula.*.pyc"))) == 1
    assert len(list((base/"prepared").rglob("_formula_fast.*.pyc"))) == 1
    return commands


def record(turn, dest):
    if not __debug__ or not sys.flags.dont_write_bytecode:
        raise RuntimeError("run with assertions and -B")
    with TemporaryDirectory() as tmp, dest.open("x", encoding="ascii") as f:
        base = Path(tmp)
        commands = setup(base)
        sources = {str(p.relative_to(base)): sha256(p.read_bytes()).hexdigest() for p in sorted(base.rglob("*.py"))}
        print(json.dumps([turn, platform.python_version(), sources]), file=f)
        for meta, order, direct, args, data, want in plan(turn):
            mode, key = meta[:2]
            times = []
            funcs = (sum_formula,reference,direct,_apply)
            arguments = (args,args,(args[1],),(read(*args),))
            expected = (str(want)+"\n").encode("ascii")
            for k in order:
                if mode == "call":
                    fn,call_args = funcs[k],arguments[k]
                    start = perf_counter_ns()
                    answer = fn(*call_args)
                    took = perf_counter_ns()-start
                    assert answer == want and type(answer) is int
                else:
                    cmd = commands[mode,key,k]
                    start = perf_counter_ns()
                    proc = run(cmd, input=data, check=True, stdout=PIPE, stderr=PIPE)
                    took = perf_counter_ns()-start
                    assert proc.stdout == expected and not proc.stderr
                times.append(took)
            print(json.dumps([meta, times], separators=(",", ":")), file=f, flush=True)
        assert not any((base/"empty").iterdir())
    print("Checked all calls and child outputs in pass", turn)


def replay(turn):
    records = (HERE/"measurements"/f"public-{turn}.jsonl").read_bytes().splitlines()
    t, version, hashes = json.loads(records[0])
    assert t == turn and len(hashes) == 24+len(FILES)
    assert all(len(bytes.fromhex(v)) == 32 for v in hashes.values())
    result = {}
    for line, (expected, order, *_) in zip(records[1:], plan(turn), strict=True):
        meta, times = json.loads(line)
        assert meta == expected and len(times) == len(order)
        assert all(type(t) is int and t > 0 for t in times)
        result[tuple(meta[:4])] = {
            METHODS[i]:median(t for k,t in zip(order,times) if k==i) for i in sorted(set(order))}
    assert len(result) == 216
    return version, hashes, result


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--turn", type=int, choices=(1,2), required=True)
    ap.add_argument("--dest", type=Path, required=True)
    opts = ap.parse_args()
    record(opts.turn, opts.dest)
