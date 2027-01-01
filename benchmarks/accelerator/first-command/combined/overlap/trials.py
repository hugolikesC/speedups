"""Measure the earliest equal request in a bounded, independent collection."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import median
import os
from subprocess import run, PIPE
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from applications import NAMES, KINDS, load, pack, mixed

METHODS = ("Map", *NAMES)
SIZES = (32, 128)
PATTERNS = ("demand", "distinct", "eight")
GROUPS = ("initial", "transfer")
BLOCKS = 11


# Omit the study-only build constraint to reproduce the measured source bytes.
def build(binary):
    sources = sorted((HERE/"solvers").glob("repeat_*.go"))
    assert {p.stem for p in sources} == {"repeat_"+k for k in NAMES}
    env = dict(os.environ, GOTOOLCHAIN="local", GOWORK="off", CGO_ENABLED="0", GOPROXY="off")
    with TemporaryDirectory() as dirname:
        work = Path(dirname)
        for f in [*sources, HERE/"bench.go"]:
            (work/f.name).write_bytes(f.read_bytes().removeprefix(b'//go:build speedups_study\n\n'))
        files = sorted(p.name for p in work.glob("*.go"))
        run(["go", "vet", *files], cwd=work, env=env, check=True)
        run(["go", "build", "-trimpath", "-buildvcs=false", "-o", str(binary.resolve()), *files],
            cwd=work, env=env, check=True)


def pool(key, seed, large):
    # Round-robin assignment gives an identifier stable meaning modulo six.
    values = {k: [] for k in KINDS}
    seen = set()
    for step in range(128):
        for item in mixed(key, seed+step, 12, large):
            line = pack(item)[:-1]
            if line in seen:
                continue
            seen.add(line)
            values[item[0]].append(line)
        if min(map(len, values.values())) >= 22:
            break
    else:
        raise ValueError((key, {k: len(v) for k, v in values.items()}))
    result = tuple(values[KINDS[i%6]][i//6] for i in range(128))
    assert len(set(result)) == 128
    return result


def streams():
    for group, initial in zip(GROUPS, (429113, 836201)):
        for j, key in enumerate(NAMES):
            seed = initial+j
            active = load(HERE / "workloads" / key / "demand.py").demand
            requests = pool(key, seed, group == "transfer")
            for n in SIZES:
                ids = active(seed, n)
                assert type(ids) is tuple and len(ids) == n and active(seed, n) == ids
                assert all(type(val) is int and 0 <= val < 128 for val in ids)
                assert len(set(val%6 for val in ids)) == 6 and 8 <= len(set(ids)) < n, (key, seed, n)
                for label, selection in zip(PATTERNS, (ids, range(n), [i%8 for i in range(n)])):
                    yield (group, key, n, label), tuple(requests[i] for i in selection)


def envelope(lines):
    return [None if item is None else b64encode(item).decode("ascii") for item in lines]


def checkcases():
    for key in NAMES:
        cases = load(HERE/"cases"/key/"cases.py").cases()
        assert len(cases) == 4
        for i, (label, lines) in enumerate(cases):
            assert 1 <= len(lines) <= 128 and all(v is None or type(v) is bytes for v in lines)
            yield dict(Label=f"{key}/{i}", Lines=envelope(lines))
    for spec, lines in streams():
        yield dict(Label=str(spec), Lines=envelope(lines))


def plans(turn):
    inputs = list(streams())
    assert len(inputs) == 288
    ids = list(range(len(inputs)))
    Random(613946).shuffle(ids)
    for i in ids if turn != 2 else ids[::-1]:
        spec, lines = inputs[i]
        rand = Random(61511+i)
        order = []
        for _ in range(BLOCKS if turn else 1):
            sub = list(range(len(METHODS)))
            rand.shuffle(sub)
            order.extend(sub)
        if turn == 2:
            order.reverse()
        encoded = envelope(lines)
        info = [i, *spec, len(set(lines)), sha256(pack(encoded)).hexdigest()]
        yield info, dict(Label=str(spec), Lines=encoded, Order=order)


def execute(binary, mode, records):
    buf = b"".join(map(pack, records))
    proc = run([str(binary.resolve(strict=True)), mode], stdout=PIPE, input=buf, check=True, timeout=120)
    lines = proc.stdout.splitlines()
    assert tuple(json.loads(lines[0])) == METHODS
    assert int(lines[-1]) == (1921 if mode == "check" else 0)
    failures = json.loads(lines[-2])
    if failures:
        raise ValueError(failures)
    return list(map(json.loads, lines[1:-2]))


def check(binary):
    assert not execute(binary, "check", list(checkcases()))
    print("Verified 1,921 packet grouping cases for every method")


def record(binary, turn, dest):
    jobs = list(plans(turn))
    results = execute(binary, "time" if turn else "alloc", [v for _, v in jobs])
    with dest.open("x", encoding="ascii") as f:
        print(json.dumps([turn, METHODS, sha256(binary.read_bytes()).hexdigest()]), file=f)
        for (spec, job), row in zip(jobs, results, strict=True):
            assert spec[-2] == row["Unique"] and len(job["Order"]) == len(row["Times"])
            print(json.dumps([spec, row["Times"]], separators=(",", ":")), file=f)
    print("Recorded", turn, flush=True)


def replay(turn):
    lines = (HERE/"measurements"/f"group-{turn}.jsonl").read_bytes().splitlines()
    t, labels, ident = json.loads(lines[0])
    assert turn == t and tuple(labels) == METHODS and len(bytes.fromhex(ident)) == 32
    result = {}
    for line, (expected, job) in zip(lines[1:], plans(turn), strict=True):
        spec, values = json.loads(line)
        assert expected == spec and all(type(v) is int and v >= 0 for v in values)
        order = job["Order"]
        assert len(order) == len(values)
        medians = {k: median(t for code, t in zip(order, values) if code == index)
                   for index, k in enumerate(METHODS)}
        assert not turn or min(medians.values()) > 0
        result[tuple(spec[1:5])] = (spec[5], medians)
    assert len(result) == 288
    return ident, result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("build", "check", "record"))
    p.add_argument("binary", type=Path)
    p.add_argument("--turn", type=int, choices=(0, 1, 2))
    p.add_argument("--dest", type=Path)
    a = p.parse_args()
    if a.mode == "build":
        build(a.binary)
    elif a.mode == "check":
        check(a.binary)
    else:
        record(a.binary, a.turn, a.dest)
