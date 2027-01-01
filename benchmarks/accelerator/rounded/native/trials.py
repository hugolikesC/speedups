"""Record or replay a controlled Go calculation for every typed problem."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from corpus import NAMES, SIZES, GROUPS, jobs, checked, request
from measure import digest

BLOCKS = 11


def plans(turn):
    rows = [(group, *spec, args, want) for group in GROUPS for spec, args, want, _ in jobs(group)]
    assert len(rows) == 144 and turn in (0, 1, 2)
    order = list(range(len(rows)))
    Random(86227).shuffle(order)
    for i in order[::-1] if turn == 2 else order:
        group, key, size, seed, args, want = rows[i]
        rand = Random(94763+i)
        plan = []
        for _ in range(BLOCKS if turn else 1):
            block = list(range(len(NAMES)))
            rand.shuffle(block)
            plan.extend(block)
        if turn == 2:
            plan.reverse()
        meta = [i, group, key, size, seed, digest(args, want)]
        yield meta, plan, request(f"{group}/{key}/{size}", args, want, plan)


def record(binary, turn, dest):
    mode = "time" if turn else "allocations"
    cases = list(plans(turn))
    meta = dict(mode=mode, turn=turn, python=platform.python_version(), system=platform.system(),
                machine=platform.machine(), methods=NAMES, binary=sha256(binary.read_bytes()).hexdigest())
    results = checked(binary, mode, [raw for _, _, raw in cases])
    with dest.open("x", encoding="ascii") as file:
        print(json.dumps(meta), file=file)
        for (spec, order, _), timings in zip(cases, results, strict=True):
            assert len(order) == len(timings)
            assert all(type(t) is int and t >= 0 for t in timings)
            print(json.dumps([spec, timings], separators=(",", ":")), file=file)
    print("Recorded", mode, turn, len(results), "cases")


def replay(turn):
    lines = (HERE/"measurements"/f"go-{turn}.jsonl").read_bytes().splitlines()
    header = json.loads(lines[0])
    assert header["turn"] == turn and header["mode"] == ("time" if turn else "allocations")
    assert header["system"] == "Darwin" and header["machine"] == "arm64"
    assert tuple(header["methods"]) == NAMES and len(bytes.fromhex(header["binary"])) == 32
    results = {}
    for (expected, order, _), line in zip(plans(turn), lines[1:], strict=True):
        spec, times = json.loads(line)
        assert spec == expected and len(times) == len(order)
        assert all(type(t) is int and t >= 0 for t in times)
        values = {name: median(t for t, pos in zip(times, order) if pos == k)
                  for k, name in enumerate(NAMES)}
        assert not turn or min(values.values()) > 0
        results[tuple(spec[1:4])] = values
    assert len(results) == 144
    return header["binary"], results


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("--turn", required=True, type=int, choices=(0, 1, 2))
    p.add_argument("--dest", required=True, type=Path)
    args = p.parse_args()
    record(args.binary, args.turn, args.dest)
