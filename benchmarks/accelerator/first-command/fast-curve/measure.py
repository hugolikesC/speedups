"""Prepare or replay function calls, one-shot commands, copied executables and complete batches."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
import shutil
from statistics import median
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from corpus import cases, jobs, raw

ROUTES = ("Original", "Arithmetic", "Reader", "Both")
ARTIFACTS = HERE / "measurements"
V1 = "8886dab57ad6527db7685d8cfeaf9b6f53d37a5ebd424370abc7da7c3a19e2c2"
V11 = "6523546f18711a1e2053969f21b0a5cc7518725d17454e21fee3eae99b2656d2"
MODES = {"memory": (240, ROUTES, 9), "alloc": (240, ROUTES, 1),
         "single": (96, ("Original", "Both"), 5), "copy": (24, ("Original", "Both"), 1),
         "batch": (48, ("Separate", "Python", "Both"), 3)}


def specifications(scope):
    if scope in ("memory", "alloc"):
        for spec, data, want in cases():
            yield spec, [data], [want.encode("ascii")]
    elif scope in ("single", "copy"):
        for group, code, n, e, answer in jobs():
            if scope != "copy" or group == "Long":
                yield (group, code, n), [raw(n, e)], [str(answer).encode("ascii")]
    else:
        pool = list(cases())[:144]
        for size in (8, 32):
            for i in range(24):
                order = list(range(len(pool)))
                Random(210936+i).shuffle(order)
                entries = [pool[k] for k in order[:size]]
                inputs = [p[1] for p in entries]
                assert len(set(inputs)) == size
                yield (str(size), i, size), inputs, [p[2].encode("ascii") for p in entries]


def fingerprint(inputs, answers):
    return sha256(b"\n".join(inputs) + b"\n=\n" + b"\n".join(answers)).hexdigest()


def schedule(scope, turn):
    size, methods, blocks = MODES[scope]
    order = list(range(size))
    Random(12038+size).shuffle(order)
    for i in (order[::-1] if turn == 2 else order):
        rng = Random(571811+size+i)
        plan = []
        for _ in range(blocks):
            block = list(range(len(methods)))
            rng.shuffle(block)
            plan.extend(block)
        yield i, plan[::-1] if turn == 2 else plan


def inner(scope, turn, records, bench):
    requests = []
    for i, plan in schedule(scope, turn):
        _, inputs, answers = records[i]
        body = dict(Label=str(i), Data=inputs[0].decode("ascii"), Want=answers[0].decode("ascii"), Order=plan)
        requests.append(json.dumps(body).encode("ascii") + b"\n")
    r = run([str(bench), "alloc" if scope == "alloc" else "time"], input=b"".join(requests),
            stdout=PIPE, stderr=PIPE, timeout=180)
    assert not r.returncode and not r.stderr, r.stderr
    rows = list(map(json.loads, r.stdout.splitlines()))
    assert rows[-1] == len(records) and len(rows) == len(records)+1
    yield from rows[:-1]


def launch(commands, expected):
    results = []
    start = perf_counter_ns()
    for command in commands:
        results.append(run(command, stdout=PIPE, stderr=PIPE, timeout=20))
    elapsed = perf_counter_ns()-start
    assert all(not r.returncode and not r.stderr for r in results), [r.stderr for r in results if r.stderr]
    assert b"".join(r.stdout for r in results) == expected
    return elapsed


def processes(scope, turn, records, original, updated):
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        for i, plan in schedule(scope, turn):
            spec, inputs, answers = records[i]
            expected = b"".join(line+b"\n" for line in answers)
            path = tmp / f"{i}.json"
            if scope == "batch":
                path.write_bytes(b"".join(line+b"\n" for line in inputs))
                separate = []
                for j, data in enumerate(inputs):
                    single = tmp / f"{i}-{j}.json"
                    single.write_bytes(data)
                    separate.append([str(original), str(single)])
                commands = [separate, [[sys.executable, "-IBS", str(HERE / "batch.py"), str(path)]],
                            [[str(updated), "--batch", str(path)]]]
            else:
                path.write_bytes(inputs[0])
                commands = [[[str(binary), str(path)]] for binary in (original, updated)]
            times = []
            for method in plan:
                if scope == "copy":
                    target = tmp / f"command-{i}-{method}"
                    selected = (original, updated)[method]
                    args = [[str(target), str(path)]]
                    start = perf_counter_ns()
                    shutil.copy(selected, target)
                    copying = perf_counter_ns()-start
                    first = launch(args, expected)
                    total = copying + first
                    again = launch(args, expected)
                    assert total >= first
                    times.extend([first, again, total])
                else:
                    times.append(launch(commands[method], expected))
            yield times


def measure(scope, turn, dest, bench, original, updated):
    assert not (scope == "alloc" and turn != 1)
    records = list(specifications(scope))
    assert len(records) == MODES[scope][0]
    meta = dict(scope=scope, turn=turn, system=platform.system(), machine=platform.machine(),
                python=platform.python_version())
    if scope in ("alloc", "memory"):
        meta["binaries"] = [sha256(bench.read_bytes()).hexdigest()]
        sequence = inner(scope, turn, records, bench.resolve(strict=True))
    else:
        meta["binaries"] = [sha256(b.read_bytes()).hexdigest() for b in (original, updated)]
        sequence = processes(scope, turn, records, original.resolve(strict=True), updated.resolve(strict=True))
    with dest.open("x", encoding="ascii") as out:
        print(json.dumps(meta), file=out, flush=True)
        for (i, plan), times in zip(schedule(scope, turn), sequence, strict=True):
            spec, inputs, answers = records[i]
            assert len(times) == len(plan) * (3 if scope == "copy" else 1)
            print(json.dumps([i, spec, fingerprint(inputs, answers), times], separators=(",", ":")), file=out, flush=True)


def replay(scope, turn):
    records = list(specifications(scope))
    filename = ARTIFACTS / f"{scope}-{turn}.jsonl"
    lines = filename.read_bytes().splitlines()
    assert len(lines) == MODES[scope][0]+1 == len(records)+1
    meta = json.loads(lines[0])
    assert [meta[k] for k in ("scope", "turn", "system", "machine")] == [scope, turn, "Darwin", "arm64"]
    assert meta["python"].startswith("3.13." if turn == 1 else "3.15.")
    if scope in ("memory", "alloc"):
        assert len(meta["binaries"]) == 1 and len(bytes.fromhex(meta["binaries"][0])) == 32
    else:
        assert meta["binaries"] == [V1, V11]
    _, methods, _ = MODES[scope]
    table = {}
    for (idx, plan), line in zip(schedule(scope, turn), lines[1:], strict=True):
        i, spec, digest, times = json.loads(line)
        expected, inputs, answers = records[i]
        assert i == idx and tuple(spec) == expected and fingerprint(inputs, answers) == digest
        assert all(type(v) is int and v >= 0 for v in times)
        if scope == "copy":
            assert len(times) == 6 and all(times[k+2] >= times[k] for k in (0, 3))
            row = {methods[m]+stage: times[3*j+off] for j, m in enumerate(plan)
                   for off, stage in enumerate(("First", "Again", "Total"))}
        else:
            assert len(times) == len(plan)
            row = {k: median(t for m, t in zip(plan, times) if m == j) for j, k in enumerate(methods)}
        assert min(row.values()) > 0 or scope == "alloc"
        table[i] = (spec, row)
    return meta["binaries"], [table[i] for i in range(len(records))]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("scope", choices=tuple(MODES))
    p.add_argument("--turn", required=True, type=int, choices=(1, 2))
    p.add_argument("--dest", required=True, type=Path)
    p.add_argument("--bench", type=Path)
    p.add_argument("--original", type=Path)
    p.add_argument("--updated", type=Path)
    a = p.parse_args()
    if a.scope in ("alloc", "memory") and not a.bench:
        p.error("supply --bench")
    if a.scope not in ("alloc", "memory") and not (a.original and a.updated):
        p.error("supply --original and --updated")
    measure(a.scope, a.turn, a.dest, a.bench, a.original, a.updated)
