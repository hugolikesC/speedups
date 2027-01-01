"""Build and test partial decoders before measuring any whole packets."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
from statistics import median
from subprocess import run, PIPE
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from applications import mixed, load, NAMES, pack

LABELS = ("Standard", *NAMES)
GROUPS = ("initial", "transfer", "escaped")
BLOCKS = 9


# Omit the study-only build constraint to reproduce the measured source bytes.
def build(path):
    files = sorted((HERE / "solvers").glob("split_*.go"))
    assert {p.stem for p in files} == {"split_"+k for k in NAMES}
    files += [HERE / "bench.go", HERE.parents[1] / "cmd" / "combined" / "envelope.go"]
    env = dict(os.environ, GOTOOLCHAIN="local", GOWORK="off", CGO_ENABLED="0", GOPROXY="off")
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        for p in files:
            (work/p.name).write_bytes(p.read_bytes().removeprefix(b'//go:build speedups_study\n\n'))
        names = sorted(p.name for p in files)
        run(["go", "vet", *names], cwd=work, env=env, check=True)
        run(["go", "build", "-trimpath", "-buildvcs=false", "-o", str(path.resolve()), *names],
            cwd=work, env=env, check=True)


def escaped(s):
    assert s[:2] == '["'
    return s[:2] + f"\\u{ord(s[2]):04x}" + s[3:]


def jobs():
    for group in GROUPS:
        for j, key in enumerate(NAMES):
            seed = (321654 if group == "initial" else 884910) + j
            values = mixed(key, seed, 32, group != "initial")
            lines = [pack(row).decode("ascii").rstrip("\n") for row in values]
            assert len(lines) == 32
            if group == "escaped":
                lines = list(map(escaped, lines))
            yield group, key, lines


def checks():
    for key in NAMES:
        cases = load(HERE/"cases"/key/"cases.py").cases()
        assert len(cases) == 8
        yield dict(Label=key, Lines=[raw.decode("utf-8") for _, raw in cases],
                   Fast=[True]*4 + [False]*4, Expected=[True]*6 + [False]*2)
    for group, key, lines in jobs():
        yield dict(Label=f"{group}/{key}", Lines=lines, Expected=[True]*len(lines))
        if group != "initial":
            continue
        varied = []
        for line in lines:
            values = json.loads(line)
            partly = json.dumps(values, separators=(", ", ": "))
            varied.extend([partly, " \t"+partly+" \r", escaped(line), line[:-1]+",0]",
                           line[:-1]+",null]", line[:-1], line[1:], line+" []",
                           json.dumps([values[0], None, values[2]]), json.dumps([*values[:2], 123])])
        yield dict(Label=f"variants/{key}", Lines=varied, Expected=([True]*3+[False]*7)*len(lines))


def execute(binary, mode, entries):
    data = b"".join(map(pack, entries))
    result = run([str(binary.resolve(strict=True)), mode], input=data, stdout=PIPE, timeout=150, check=True)
    out = result.stdout.splitlines()
    assert json.loads(out[0]) == list(LABELS)
    assert int(out[-1]) == sum(len(row["Lines"]) for row in entries)
    failures = json.loads(out[-2])
    assert set(failures).issubset(NAMES)
    assert len(out) == (3 if mode == "check" else len(entries)+3)
    return failures, [json.loads(line) for line in out[1:-2]]


def check(binary):
    entries = list(checks())
    failures, _ = execute(binary, "check", entries)
    total = sum(len(v["Lines"]) for v in entries)
    assert total == 10176
    print("Checked", total, "lines with", len(failures), "ineligible methods", flush=True)
    return failures


def schedule(turn, failures):
    available = [j for j, key in enumerate(LABELS) if key not in failures]
    raw = list(jobs())
    order = list(range(len(raw)))
    Random(217400).shuffle(order)
    for i in order if turn == 1 else order[::-1]:
        group, key, lines = raw[i]
        digest = sha256(pack(lines)).hexdigest()
        rand = Random(678153+i)
        plan = []
        for _ in range(BLOCKS):
            part = available.copy()
            rand.shuffle(part)
            plan.extend(part)
        if turn == 2:
            plan.reverse()
        yield [i, group, key, digest], dict(Label=f"{group}/{key}", Lines=lines, Plan=plan)


def record(binary, turn, dest):
    failures = check(binary)
    rows = list(schedule(turn, failures))
    errors, times = execute(binary, "time", [entry for spec, entry in rows])
    assert not errors and len(rows) == 72
    meta = dict(turn=turn, binary=sha256(binary.read_bytes()).hexdigest(), excluded=failures, labels=LABELS)
    with dest.open("x", encoding="ascii") as file:
        print(json.dumps(meta), file=file)
        for (spec, job), ns in zip(rows, times, strict=True):
            assert len(ns) == len(job["Plan"]) and min(ns) > 0
            print(json.dumps([spec, ns], separators=(",", ":")), file=file)


def replay(turn):
    lines = (HERE/"measurements"/f"split-{turn}.jsonl").read_bytes().splitlines()
    head = json.loads(lines[0])
    assert head["turn"] == turn and tuple(head["labels"]) == LABELS
    assert len(bytes.fromhex(head["binary"])) == 32
    excluded = head["excluded"]
    assert set(excluded).issubset(NAMES)
    values = {}
    for line, (expected, job) in zip(lines[1:], schedule(turn, excluded), strict=True):
        spec, ns = json.loads(line)
        plan = job["Plan"]
        assert spec == expected and len(ns) == len(plan) and min(ns) > 0
        values[spec[1], spec[2]] = {k: median(v for p, v in zip(plan, ns) if p == j)
                                    for j, k in enumerate(LABELS) if k not in excluded}
    assert len(values) == 72
    return head["binary"], excluded, values


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("build", "check", "record"))
    p.add_argument("binary", type=Path)
    p.add_argument("--turn", type=int, choices=(1, 2))
    p.add_argument("--dest", type=Path)
    a = p.parse_args()
    if a.mode == "build":
        build(a.binary)
    elif a.mode == "check":
        print(check(a.binary))
    else:
        record(a.binary, a.turn, a.dest)
