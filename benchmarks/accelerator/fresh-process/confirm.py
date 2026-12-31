"""Run paired whole-process measurements, preserving the order and all successful timings."""
from pathlib import Path
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import argparse
import json
import platform
import random
import subprocess
import sys
import tempfile
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check
import direct
from roster import APPS, get
import wire

HELD = {"rect": ["AS", "BJ", "BT", "CI", "D", "AA"],
        "text": ["AY", "BO", "BU", "CJ", "G", "AE"],
        "reach": ["BD", "BP", "BW", "CO", "R", "AM"],
        "span": ["BH", "BQ", "BY", "CR", "V", "AN"]}
SEALED = "9db4bdc45dbca18282975e83bba73665e31fa8328e260a2f988fea2595b8737e"
FAMILY = ("rect", "text", "reach", "span")
FIXED = dict(rect="CI", text="AE", reach="BW", span="CR")
MODES = "A012345PF"
LABELS = ("single", "medium", "large")
REPS = 5


def digest(data):
    return sha256(data).hexdigest()


def verify_new():
    rows = []
    codes = sorted(code for apps in HELD.values() for code in apps)
    assert len(set(codes)) == 24
    for code in codes:
        for name in ("README.md", "check.py", "workload.py"):
            raw = (HERE / "new" / code / name).read_bytes()
            rows.append(f"{digest(raw)}  {code}/{name}\n")
    actual = digest("".join(rows).encode("ascii"))
    if actual != SEALED:
        raise ValueError("new generator fingerprints changed")


def jobs():
    result = []
    for phase, mapping in (("familiar", APPS), ("new", HELD)):
        for kind in FAMILY:
            for code in mapping[kind]:
                for size, (n, q) in zip(LABELS, ((96, 1), (4096, 256), (32768, 3072))):
                    if size == "large" and kind == "reach":
                        n, q = 6144, 3072
                    i = len(result)
                    result.append(dict(number=i, phase=phase, kind=kind, app=code,
                                       size=size, seed=657281 + 37*i, n=n, q=q))
    random.Random(621957).shuffle(result)
    return result


def order(number, rep, turn):
    methods = list(MODES)
    random.Random(33501+number*100+rep).shuffle(methods)
    return "".join(methods if turn == 1 else reversed(methods))


def generator(job):
    if job["phase"] == "familiar":
        return get("applications", job["kind"], job["app"])
    path = HERE / "new" / job["app"] / "workload.py"
    spec = spec_from_file_location("fresh_" + job["app"], path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.generate


def fixture(job):
    kind, n, q = job["kind"], job["n"], job["q"]
    data, requests = generator(job)(job["seed"], n, q)
    if len(data) != n or len(requests) != q:
        raise ValueError(("length", job))
    raw = wire.encode(kind, data, requests)
    if not check.same(wire.decode(raw), (kind, data, requests)):
        raise ValueError(("type", job))
    expected = wire.output(kind, direct.SOLVE[kind](data, requests))
    return raw, expected


def timing(clock, binary, folder, job, turn):
    inp, answer = folder/"input.sb", folder/"answer.bin"
    raw, expected = fixture(job)
    inp.write_bytes(raw)
    answer.write_bytes(expected)
    sequence = "".join(order(job["number"], rep, turn) for rep in range(REPS))
    cmd = [clock, binary, inp, answer, sys.executable, HERE/"run.py",
           FIXED[job["kind"]], sequence]
    run = subprocess.run(cmd, capture_output=True, timeout=300)
    replies = [s.split() for s in run.stdout.decode("ascii").splitlines()]
    if (run.returncode or len(replies) != len(sequence)
            or any(len(t) != 3 or t[0] != a or t[2] != "1" or int(t[1]) <= 0
                   for a, t in zip(sequence, replies))):
        raise RuntimeError((job, run.returncode, replies, run.stderr[:140]))
    return dict(job=job, input=digest(raw), answer=digest(expected),
                order=sequence, ns=[int(t[1]) for t in replies])


def row_medians(rec):
    return {m: median(v for tag, v in zip(rec["order"], rec["ns"]) if tag == m)
            for m in MODES}


def write_pass(args):
    verify_new()
    clock = args.clock.resolve()
    binary = args.binary.resolve()
    turn = args.turn
    order_jobs = jobs()
    if turn == 2:
        order_jobs.reverse()
    meta = dict(turn=turn, python=platform.python_version(), machine=platform.machine(),
                os=platform.system(), clock=digest(clock.read_bytes()),
                binary=digest(binary.read_bytes()), repetitions=REPS)
    with tempfile.TemporaryDirectory() as tmp, args.out.open("x", encoding="ascii") as file:
        print(json.dumps(meta), file=file, flush=True)
        for i, job in enumerate(order_jobs, 1):
            rec = timing(clock, binary, Path(tmp), job, turn)
            print(json.dumps(rec, separators=(",", ":")), file=file, flush=True)
            times = row_medians(rec)
            base = min(times[m] for m in MODES if m != "A")
            print(i, job["phase"], job["kind"], job["app"], job["size"],
                  f"auto {times['A']/1e6:.3f} ms, best/auto {base/times['A']:.3f}", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("turn", type=int, choices=(1, 2))
    p.add_argument("binary", type=Path)
    p.add_argument("clock", type=Path)
    p.add_argument("out", type=Path)
    write_pass(p.parse_args())
