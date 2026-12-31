"""Frozen tree-join trials. Use trusted installed programs and study inputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reference as ref
import wire

MODES = "CEPSQ"
SIZES = (16, 1024, 8192)
FAN = (1, 4, 8, 16, 32, 48, 64)
MANIFEST = "aa7e32b21379fe12bd3345eaae32bf6678675891d48507749aee2739b39564e5"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def seal(folder):
    lines = []
    for name in sorted(ref.ALL):
        for filename in ("README.md", "check.py", "workload.py"):
            rel = f"{name}/{filename}"
            lines.append(f"{digest((folder/rel).read_bytes())}  {rel}\n")
    return digest("".join(lines).encode("ascii"))


def specs():
    for folder, names, base in [("applications", ref.APPS, 4628903), ("new", ref.ALL, 5628903)]:
        for size in SIZES:
            for i, name in enumerate(names):
                yield (folder, name, size, base + 19*size + i)
    for size in FAN:
        yield ("fanout", "star", size, 0)


def schedule(turn):
    jobs = list(range(144+len(FAN)))
    random.Random(6231104).shuffle(jobs)
    return jobs if turn==1 else jobs[::-1]


def order(number, turn):
    rng = random.Random(441240+number)
    sequence = []
    for _ in range(5):
        tags = list(MODES)
        rng.shuffle(tags)
        sequence.extend(tags)
    return "".join(sequence if turn==1 else sequence[::-1])


def make(spec):
    folder, name, size, seed = spec
    if folder == "fanout":
        child = tuple(((1,0,-1,2)[i%4], 7, 0, 0) for i in range(size))
        tables = (((2,7,3,0),),) + (child,)*4
        return tables, ((0,1,1),)*4, 2
    return ref.load(folder, name).generate(seed, size)


def build(spec, number):
    folder, name, size, seed = spec
    args = make(spec)
    ref.validate(*args)
    answer, peak = ref.oracle(*args)
    ref.answer_types(answer)
    if folder == "fanout":
        assert answer == ((3, size**4, 2*sum(r[0] for r in args[0][1])**4),)
    bound = ref.integer_bound(args[0])
    assert bound <= 2**120 and peak < 2**63, (number,bound,peak)
    matches = sum(n for k,n,s in answer)
    assert matches <= 20000000, (number,matches)
    raw, expected = wire.pack(*args), wire.encode(answer)
    assert wire.unpack(raw)==args and wire.decode(expected)==answer
    info = dict(number=number, folder=folder, name=name, n=size, seed=seed,
                rows=list(map(len,args[0])), matches=matches, groups=len(answer),
                source=digest(raw), answer=digest(expected))
    return info, raw, expected


def meta(binary, clock, turn):
    return dict(python=platform.python_version(), system=platform.system(),
                arch=platform.machine(), sqlite=sqlite3.sqlite_version,
                binary=digest(binary.read_bytes()), clock=digest(clock.read_bytes()),
                reserved=MANIFEST, turn=turn)


def execute(binary, clock, raw, expected, tmp, sequence):
    job, answer = tmp/"file.jt", tmp/"answer"
    job.write_bytes(raw)
    answer.write_bytes(expected)
    child = subprocess.run([clock.resolve(), binary.resolve(), job, answer, sys.executable,
                            HERE/"run.py", sequence], capture_output=True, check=True, timeout=600)
    records = [s.split() for s in child.stdout.decode("ascii").splitlines()]
    assert len(records)==len(sequence) and not child.stderr
    assert all(tag==k and int(ns)>0 and ok=="1" for (tag,ns,ok),k in zip(records,sequence))
    return [int(ns) for k,ns,ok in records]


def run(opts):
    turn = opts.turn
    items = list(specs())
    trial = opts.smoke
    if not trial:
        assert seal(HERE/"new") == MANIFEST
    selected = [4, 31, 55, 144, 146] if trial else schedule(turn)
    with TemporaryDirectory() as tmp, opts.dest.open("x", encoding="ascii") as out:
        print(json.dumps(meta(opts.binary, opts.clock, turn)), file=out, flush=True)
        for i, number in enumerate(selected,1):
            info, raw, expected = build(items[number],number)
            sequence = order(number,turn) if not trial else MODES
            times = execute(opts.binary,opts.clock,raw,expected,Path(tmp),sequence)
            record = dict(job=info, sequence=sequence, ns=times)
            print(json.dumps(record,separators=(",",":")),file=out,flush=True)
            print(i, number, info["folder"], info["name"], info["n"], info["matches"],flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("turn", type=int, choices=(1,2))
    for arg in ("binary", "clock", "dest"):
        p.add_argument(arg, type=Path)
    p.add_argument("--smoke", action="store_true")
    run(p.parse_args())
