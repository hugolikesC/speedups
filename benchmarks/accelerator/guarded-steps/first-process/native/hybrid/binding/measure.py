"""Measure a fresh Python command, first import and first computation separately."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from subprocess import run, PIPE
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import trial as base

METHODS = ("direct", "specialist", "ctypes", "native")
SIZES = (8, 1_000_000)
FILES = ("binding.c", "stepfast.h", "build.py", "verify.py", "measure.py", "client.py", "PLAN.md")


def sources():
    hashes = {k: base.base.digest(HERE/k) for k in FILES}
    text = "".join(f"{v}  {k}\n" for k, v in hashes.items())
    if (HERE/"candidate.sha256").read_bytes() != text.encode("ascii"):
        raise RuntimeError("binding source mismatch")
    return dict(current=hashes, previously=base.sources())


def plan(turn):
    rng = Random(91823251)
    jobs = []
    for name in base.ALL:
        for count in SIZES:
            order = []
            for _ in range(3):
                block = list(METHODS)
                rng.shuffle(block)
                order.extend(block)
            jobs.append((name, count, order if turn == 1 else order[::-1]))
    rng.shuffle(jobs)
    return jobs if turn == 1 else jobs[::-1]


def seed(turn, name):
    return (22_906_633, 40_151_893)[turn-1] + base.ALL.index(name)


def launch(root, method, name, arg, n, expected):
    cmd = [sys.executable, "-IBS", "-bb", str(HERE/"client.py"), str(root), method,
           str(base.program(name)), str(arg), str(n)]
    start = perf_counter_ns()
    child = run(cmd, stdout=PIPE, stderr=PIPE)
    duration = perf_counter_ns() - start
    if child.returncode or child.stderr:
        raise RuntimeError((name, method, child.returncode, child.stderr))
    row, sep, out = child.stdout.partition(b"\n")
    assert sep and out == (repr(expected)+"\n").encode("ascii"), (name, method, out, expected)
    setup, call = map(int, row.split())
    assert (setup == 0 if method in METHODS[:2] else setup > 0)
    assert call > 0 and setup + call <= duration
    return [duration, setup, call]


def measure(directory, turn, destination):
    native = "libstepfast." + ("dylib" if sys.platform == "darwin" else "so")
    files = {k: base.base.digest(directory/k) for k in ("stepfast.py", native, "stepfast_native.abi3.so")}
    assert files["stepfast.py"] == base.base.digest(HERE.parent/"stepfast.py")
    header = dict(turn=turn, system=platform.system(), cpu=platform.machine(),
                  os=platform.mac_ver()[0] or platform.release(),
                  python=platform.python_version(), binaries=files, sources=sources())
    destination.mkdir(parents=True, exist_ok=True)
    path = destination/f"pass-{turn}.jsonl"
    with path.open("x", encoding="ascii") as stream:
        def save(row):
            print(json.dumps(row, separators=(",", ":")), file=stream, flush=True)
        save(header)
        for i, (name, n, order) in enumerate(plan(turn), 1):
            arg = seed(turn, name)
            state, answer = base.reference(name, arg, n)
            times = [launch(directory, method, name, arg, n, answer) for method in order]
            save([name, n, arg, state, answer, order, times])
            print(turn, i, name, n, flush=True)
    return path


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("turn", type=int, choices=(1, 2))
    parser.add_argument("destination", type=Path)
    arg = parser.parse_args()
    print(measure(arg.directory.resolve(), arg.turn, arg.destination.resolve()))
