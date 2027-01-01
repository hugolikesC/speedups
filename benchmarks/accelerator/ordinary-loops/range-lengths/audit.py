"""Reproduce the published tables from the four unmodified timing files."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and sys.argv[1:] == ["verify"]:
    from runpy import run_path
    run_path(str(HERE.parent / "release043/replay.py"))["replay"](__file__)

sys.path.insert(0, str(HERE))
from measure import ROOT, METHODS, MODES, HUGE, SIZES, NAMES, plan, reference, replay, sizes
import check_length

VERSIONS = ("313","315")
TURNS = (1,2)
BOUNDARY = dict(call="In memory", empty="Empty", prepared="Prepared", huge="Large")


def verify_sizes():
    """Independently count all visits from the input source, without iterating."""
    from math import isqrt
    import ast

    def number(node, params):
        if isinstance(node, ast.Name):
            return params[node.id]
        if isinstance(node, ast.Constant):
            assert type(node.value) is int
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -number(node.operand, params)
        assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub))
        left, right = number(node.left, params), number(node.right, params)
        return left + right if isinstance(node.op, ast.Add) else left - right

    count = 0
    for i, key in enumerate(NAMES):
        folder, app, _ = check_length.load(key)
        module = ast.parse((folder / "workload.py").read_bytes())
        fn, = [f for f in module.body if isinstance(f,ast.FunctionDef) and f.name == "total"]
        names = [a.arg for a in fn.args.posonlyargs + fn.args.args]
        ranges = [node for node in ast.walk(fn)
                  if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=="range"]
        assert len(ranges) == 1 + (i >= 16)
        for seed in (0,1,*check_length.SEEDS):
            for n in (0,1,8,384,385,1000,2000,200000,HUGE):
                params = dict(zip(names,app["generate"](seed+i,n),strict=True))
                lengths = []
                for expr in ranges:
                    assert 2 <= len(expr.args) <= 3 and isinstance(expr.args[1],ast.BinOp)
                    axis = range(*(number(x,params) for x in expr.args))
                    assert max(abs(axis.start),abs(axis.stop)) <= 10**15
                    assert 1 <= abs(axis.step) <= 3
                    assert abs(axis.stop-axis.start)==len(axis)*abs(axis.step)
                    lengths.append(len(axis))
                rows = isqrt(n)
                columns = (n + rows - 1)//rows if n else 0
                expected = [n] if i < 16 else [rows,columns]
                assert sorted(lengths)==sorted(expected),(key,n,lengths,expected)
                count += 1
    print("Checked",count,"input shapes against the source ranges",flush=True)


def checks():
    verify_sizes()
    for line in (HERE/"candidate.sha256").read_text(encoding="ascii").splitlines():
        digest,name = line.split()
        path = ROOT / name
        assert sha256(path.read_bytes()).hexdigest() == digest, name
    for mode in MODES:
        assert [(k,n,seq[::-1]) for k,n,seq in reversed(plan(1,mode))] == plan(2,mode)
    check_length.applications()
    check_length.development()
    check_length.earlier()


def collect():
    versions,groups = {},{}
    for turn in TURNS:
        expected = reference(turn)
        for v in VERSIONS:
            version,rows = replay(v,turn,expected)
            assert version == versions.setdefault(v,version)
            for mode in MODES:
                for size in sizes(mode):
                    batch = {k:rows[mode,size,k] for k in NAMES}
                    assert all(row["old"] == "original" for row in batch.values())
                    assert all((row["route"] == "original") == (size == 8)
                               for row in batch.values())
                    if size != 8:
                        assert Counter(r["route"] for r in batch.values()) == dict(grid=3,rounded=8,powers=13)
                    groups[v,mode,size,turn] = batch
    return versions,groups


def mean(batch,method):
    return sum(r[method] for r in batch.values()) / (len(batch)*1000)


def ratio(batch,method):
    return sum(r[method] for r in batch.values()) / sum(r["selected"] for r in batch.values())


def compare(batch,method):
    signs = [(r[method]>r["selected"])-(r[method]<r["selected"]) for r in batch.values()]
    value,key = min((r[method]/r["selected"],k) for k,r in batch.items())
    counts = "/".join(str(signs.count(x)) for x in (1,0,-1))
    return f"{counts} | {value:.4f}× ({key})"


def tables(versions,groups):
    p = ["# One range at a given start and length", "",
         "Every row represents all 24 programs. Divide sums of three-sample job medians. "
         "Ratios above one favour the new engine. A win requires a ratio above 1.10 "
         "before rounding on both passes of the same interpreter, size and boundary. "
         "Empty and prepared refer to bytecode directories in separate process launches.", "",
         "| Python | Boundary | Size | Old / new shortcuts | Plain / new 1 | Plain / new 2 | Win | 0.42 / new 1 | 0.42 / new 2 | Win | Specialist / new 1 | Specialist / new 2 | Win |",
         "| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- |"]
    for v in VERSIONS:
        for mode in MODES[:-1]:
            for n in sizes(mode):
                batches = [groups[v,mode,n,t] for t in TURNS]
                used = sum(r["route"] != "original" for r in batches[0].values())
                line = f"| {versions[v]} | {BOUNDARY[mode]} | {n:,} | 0 / {used} |"
                for control in ("plain","previous","specialist"):
                    a,b = (ratio(batch,control) for batch in batches)
                    mark = "Yes" if min(a,b)>1.10 else "No"
                    line += f" {a:.4f}× | {b:.4f}× | {mark} |"
                p.append(line)
    p += ["","## Absolute costs and individual losses","",
          "All times below are in microseconds, the mean of the 24 per-job medians. "
          "The last six columns give faster, tied and slower job counts for the new engine "
          "and the smallest baseline / new ratio, with the identifier of that job. "
          "Small jobs ran the original function through both engines.", "",
          "| Python | Pass | Boundary | Size | Plain | 0.42 | New | Specialist | vs plain | Worst | vs 0.42 | Worst | vs specialist | Worst |",
          "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- | ---: | --- |"]
    for v in VERSIONS:
        for mode in MODES[:-1]:
            for n in sizes(mode):
                for t in TURNS:
                    batch = groups[v,mode,n,t]
                    line = f"| {versions[v]} | {t} | {BOUNDARY[mode]} | {n:,} |"
                    for method in METHODS:
                        line += f" {mean(batch,method):.3f} |"
                    for control in ("plain","previous","specialist"):
                        line += f" {compare(batch,control)} |"
                    p.append(line)
    p += ["","## Large jobs after imports","",
          f"At input size {HUGE:,}, compare only the two bounded calculations. "
          "These are mean and maximum job medians in microseconds. "
          "No literal or earlier loop was timed or extrapolated here.", "",
          "| Python | Pass | New mean | New maximum | Specialist mean | Specialist maximum |",
          "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for v in VERSIONS:
        for t in TURNS:
            batch = groups[v,"huge",HUGE,t]
            line = f"| {versions[v]} | {t} |"
            for method in ("selected","specialist"):
                peak,key = max((r[method]/1000,k) for k,r in batch.items())
                line += f" {mean(batch,method):.3f} | {peak:.3f} ({key}) |"
            p.append(line)
    p += ["","## Choices and exact large answers","",
          "Each row links the original contributor's loop and specialist. "
          "The answer for each input must agree across both interpreters and with the specialist. "
          "The method is the one chosen at the largest size. "
          "Times are the four individual job medians for the new engine in microseconds.", "",
          "| Job | Method | Pass 1 answer | Pass 2 answer | 3.13 first | 3.13 second | 3.15 first | 3.15 second |",
          "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name in NAMES:
        rows = [groups[v,"huge",HUGE,t][name] for v in VERSIONS for t in TURNS]
        assert rows[0]["answer"] == rows[2]["answer"] and rows[1]["answer"] == rows[3]["answer"]
        route = " / ".join(dict.fromkeys(row["route"] for row in rows))
        times = " | ".join(f"{r['selected']/1000:.3f}" for r in rows)
        p.append(f"| [{name}](applications/{name}/workload.py) | {route} | {rows[0]['answer']} | "
                 f"{rows[1]['answer']} | {times} |")
    return "\n".join(p)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("write","verify"))
    args = p.parse_args()
    checks()
    text = tables(*collect())
    path = HERE / "TABLES.md"
    if args.action == "write":
        path.write_text(text,encoding="utf-8")
    else:
        assert path.read_text(encoding="utf-8") == text
    print("Verified 2,304 ordinary-size calls, 576 giant calls and 2,304 launches")
