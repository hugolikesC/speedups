"""Compare processing identical packets through two complete command implementations."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import median
from subprocess import PIPE, run
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from trials import streams, pack, SIZES, PATTERNS, GROUPS
from applications import expected

METHODS = ("combined", "shared")
MODES = {"call": 9, "launch": 3}


def digest(obj):
    return sha256(obj).hexdigest()


def tuples(value):
    # The independent specialist functions accept the generators' tuples.
    if isinstance(value, list):
        return tuple(tuples(v) for v in value)
    if isinstance(value, dict):
        return {k: tuples(v) for k, v in value.items()}
    return value


def plan(mode, turn):
    rng = Random(7201293)
    entries = [(tag, lines) for tag, lines in streams()
               if mode == "call" or tag[0] == "transfer"]
    assert len(entries) == (288 if mode == "call" else 144)
    rng.shuffle(entries)
    tasks = []
    for tag, lines in entries:
        packet = b"\n".join(lines)+b"\n"
        requested = tuple(tuples(json.loads(line)) for line in lines)
        want = b"".join(pack(answer) for answer in expected(tag[1], requested))
        assert len(want.splitlines()) == tag[2] and len(want) <= 32 << 20
        order = []
        for _ in range(MODES[mode]):
            pair = [0, 1]
            rng.shuffle(pair)
            order.extend(pair)
        info = [*tag, len(set(lines)), digest(packet), digest(want)]
        tasks.append((info, packet, want, order if turn == 1 else order[::-1]))
    yield from tasks if turn == 1 else tasks[::-1]


def calls(folder, tasks):
    requests = [pack(dict(Data=b64encode(data).decode("ascii"), Want=b64encode(want).decode("ascii"),
                          Order=order)) for _, data, want, order in tasks]
    proc = run([str(folder/"compare")], input=b"".join(requests), stdout=PIPE, check=True, timeout=300)
    yield from map(json.loads, proc.stdout.splitlines())


def launches(folder, tasks):
    programs = [[str(folder/k), "-"] for k in METHODS]
    for _, data, want, order in tasks:
        times = []
        for j in order:
            cmd = programs[j]
            start = perf_counter_ns()
            proc = run(cmd, input=data, stdout=PIPE, stderr=PIPE, check=True)
            times.append(perf_counter_ns()-start)
            assert proc.stdout == want and not proc.stderr
        yield times


def record(mode, turn, folder, out):
    sources = {k: digest((folder/k).read_bytes()) for k in (*METHODS, "compare")}
    tasks = list(plan(mode, turn))
    test = calls if mode == "call" else launches
    with out.open("xb") as f:
        f.write(pack([mode, turn, sources]))
        for (info, _, _, order), times in zip(tasks, test(folder, tasks), strict=True):
            assert len(order) == len(times) and min(times) > 0
            f.write(pack([info, order, times]))
            f.flush()
    print(mode, turn, len(tasks), "complete packets, all answers checked")


def replay(mode, turn):
    path = HERE/"measurements"/f"{mode}-{turn}.jsonl"
    lines = path.read_bytes().splitlines()
    actual, number, programs = json.loads(lines[0])
    assert actual == mode and number == turn
    assert set(programs) == set((*METHODS, "compare"))
    assert all(len(bytes.fromhex(v)) == 32 for v in programs.values())
    table = {}
    for buf, (info, _, _, order) in zip(lines[1:], plan(mode, turn), strict=True):
        meta, labels, times = json.loads(buf)
        assert meta == info and order == labels and len(times) == len(labels)
        assert all(type(t) is int and t > 0 for t in times)
        table[tuple(info[:4])] = tuple(median(t for t, k in zip(times, labels) if k == i)
                                      for i in (0, 1))
    return programs, table


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=MODES)
    p.add_argument("folder", type=Path)
    p.add_argument("--dest", type=Path, required=True)
    p.add_argument("--turn", choices=(1, 2), type=int, required=True)
    args = p.parse_args()
    record(args.mode, args.turn, args.folder.resolve(), args.dest)
