"""Time fresh native and Python sums from process creation through exit."""
from argparse import ArgumentParser
from math import prod
from pathlib import Path
from random import Random
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cases
from cases import digest, packed

SIZES = ("short", "middle", "large")
LENGTHS = {2: (4, 512, 4096), 3: (4, 64, 240), 4: (4, 20, 56)}
CONTROLS = (1, 16, 64, 96)


def specs():
    for t, scale in enumerate(SIZES):
        for i, code in enumerate(cases.ALL):
            yield "new", code, scale, 629197 + 31*t + i
    for code in cases.ALL:
        yield "corpus", code, "documents", 0
    for n in CONTROLS:
        yield "control", "independent", str(n), 2702 + n


def methods(spec):
    return "APDB" if spec[0] == "new" else "APDBX"


def order(turn):
    ids = list(range(100))
    Random(900052).shuffle(ids)
    return ids if turn == 1 else ids[::-1]


def sequence(i, spec, turn):
    r = Random(713179 + i)
    plan = []
    for _ in range(5):
        block = list(methods(spec))
        r.shuffle(block)
        plan.extend(block)
    return "".join(plan if turn == 1 else plan[::-1])


def inputs(i, spec, tables):
    folder, name, scale, seed = spec
    module = cases.workload(folder, name)
    names, edges, expr = cases._parse(module.SOURCE)
    if folder == "new":
        n = LENGTHS[len(names)][SIZES.index(scale)]
    elif folder == "corpus":
        n = 0
    else:
        n = int(scale)
    example = cases.scenario(folder, name, n, seed, tables)
    raw = packed(example["tables"])
    answer = (example["answer"]+"\n").encode("ascii")
    src = example["source"]
    rows = [len(example["tables"][k]) for k in names]
    record = dict(id=i, folder=folder, name=name, scale=scale, seed=seed, n=n, rows=rows,
                  choices=prod(rows), length=len(raw), data=digest(raw), text=digest(src.encode("ascii")),
                  result=digest(answer))
    return record, raw, answer, src, Path(module.__file__).resolve()


def timed(cmd, answer, i, method):
    t = perf_counter_ns()
    x = subprocess.run(cmd, capture_output=True, timeout=300)
    elapsed = perf_counter_ns()-t
    if x.returncode or x.stderr or x.stdout != answer:
        raise RuntimeError((i,method,x.returncode,x.stdout[:150],x.stderr[:250],answer[:150]))
    assert elapsed > 0
    return elapsed


def measure(opts):
    exe = opts.python.absolute()
    fast, other = opts.primary.absolute(), opts.compare.absolute()
    meta = cases.confirm.runtime(exe)
    files = dict(primary=digest(fast.read_bytes()), compare=digest(other.read_bytes()))
    sealed = cases.confirm.seal(HERE/"new") if not opts.pilot else "pilot"
    if not opts.pilot:
        assert sealed == (HERE/"RESERVED.txt").read_text().strip()
    meta.update(turn=opts.turn, fingerprint=sealed, snapshot=cases.transfer.SOURCE,
                files=files, revision=cases.confirm.REVISION)
    jobs = list(specs())
    tables = cases.transfer.prepare()
    ids = [72,96,97] if opts.pilot else order(opts.turn)
    with TemporaryDirectory() as tmp, opts.dest.open("xb") as out:
        out.write(packed(meta)+b"\n")
        path = Path(tmp)/"input.json"
        for rank,i in enumerate(ids,1):
            spec = jobs[i]
            data, raw, answer, source, problem = inputs(i,spec,tables)
            path.write_bytes(raw)
            child = [exe, "-I", "-B", HERE/"child.py"]
            commands = {"P": [*child, "P", source, path], "D": [*child, "D", problem, path],
                        "A": [fast,source,path], "B": [other,"B",source,path], "X": [other,"X",spec[1],path]}
            seq = sequence(i,spec,opts.turn)
            ns = [timed(commands[m], answer, i, m) for m in seq]
            assert path.read_bytes() == raw
            out.write(packed(dict(job=data, sequence=seq, ns=ns))+b"\n")
            out.flush()
            print(rank, i, *spec[:3], flush=True)
    assert files == dict(primary=digest(fast.read_bytes()), compare=digest(other.read_bytes()))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("turn",type=int,choices=(1,2))
    p.add_argument("python",type=Path)
    p.add_argument("primary",type=Path)
    p.add_argument("compare",type=Path)
    p.add_argument("dest",type=Path)
    p.add_argument("--pilot",action="store_true")
    measure(p.parse_args())
