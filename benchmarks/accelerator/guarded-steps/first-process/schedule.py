"""First invocation only. The programs are trusted local study fixtures."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from shutil import which
from subprocess import run, PIPE
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
DEV = tuple(f"{p}{i}" for p in "abc" for i in range(1, 9))
NEW = tuple(f"d{i}" for i in range(1, 13))
ALL = DEV + NEW
METHODS = ("ordinary", "specialist", "stepfile", "node")
SIZES = {"main": (8, 1_000_000), "scale": (10_000_000,)}
NAMES = {"main": ALL, "scale": NEW}
ENGINE = ("engine.js", "reader.js", "main.c", "build.py", "stepfile.js",
          "control.py", "schedule.py")


def program(name):
    if name in DEV:
        return HERE.parent / "programs" / (name + ".py")
    if name in NEW:
        return HERE / "transfer" / (name + ".py")
    raise ValueError(name)


def seed(turn, name):
    return (73_012_961, 18_520_049)[turn-1] + ALL.index(name)


def fingerprint():
    def digest(path):
        return sha256(path.read_bytes()).hexdigest()
    return {**{k: digest(HERE/k) for k in ENGINE},
            **{k+".py": digest(program(k)) for k in ALL}}


def pin():
    hashes = fingerprint()
    for files, key in [(ENGINE, "compiler"), (tuple(k+".py" for k in NEW), "transfer")]:
        text = "".join(f"{hashes[k]}  {k}\n" for k in files)
        if (HERE / (key+".sha256")).read_text(encoding="ascii") != text:
            raise ValueError("changed " + key)
    legacy = "".join(f"{hashes[k+'.py']}  programs/{k}.py\n" for k in DEV)
    if (HERE.parent / "programs.sha256").read_text(encoding="ascii") != legacy:
        raise ValueError("changed development files")
    return hashes


def plan(group, turn):
    rng = Random(691012 if group == "main" else 610317)
    cases = []
    for name in NAMES[group]:
        for n in SIZES[group]:
            order = []
            for _ in range(3):
                block = list(METHODS)
                rng.shuffle(block)
                order.extend(block)
            cases.append((name, n, order if turn == 1 else order[::-1]))
    rng.shuffle(cases)
    return cases if turn == 1 else cases[::-1]


def reference(name, argument, n, *, check_control=True):
    # Only import and execute the frozen trusted study files here.
    where = program(name)
    ns = {"__name__": "rule_file", "__file__": str(where)}
    exec(compile(where.read_bytes(), str(where), "exec"), ns)
    start = ns["initial"](argument)
    checked(start)
    state = start
    step = ns["step"]
    for _ in range(n):
        state = step(*state)
    checked(state)
    assert len(state) == len(start)
    if check_control:
        other = ns["control"](start, n)
        checked(other)
        assert state == other, (name, argument, n, state, other)
    return start, state


def checked(t):
    assert type(t) is tuple and 1 <= len(t) <= 16
    assert all(type(x) is int and -(1 << 63) <= x < (1 << 63) for x in t), t


def command(method, exe, node, file, argument, n):
    if method in METHODS[:2]:
        prefix = [sys.executable, "-IBS", "-bb", str(HERE/"control.py"), method]
    elif method == "stepfile":
        prefix = [str(exe)]
    elif method == "node":
        prefix = [node, str(HERE/"stepfile.js")]
    else:
        raise ValueError(method)
    return prefix + [str(file), str(argument), str(n)]


def trial(method, exe, node, name, argument, n, answer):
    cmd = command(method, exe, node, program(name), argument, n)
    t = perf_counter_ns()
    result = run(cmd, stdout=PIPE, stderr=PIPE)
    elapsed = perf_counter_ns()-t
    assert elapsed > 0
    if (result.returncode or result.stderr or
            result.stdout != (repr(answer)+"\n").encode("ascii")):
        raise RuntimeError((name, argument, n, method, result.returncode,
                            result.stdout, result.stderr, answer))
    return elapsed


def record(group, turn, dest, exe):
    node = which("node")
    assert node and exe.is_file()
    version = run([node, "--version"], check=True, stdout=PIPE).stdout.decode("ascii").strip()
    head = dict(group=group, turn=turn, python=platform.python_version(), node=version,
                system=platform.system(), os=platform.mac_ver()[0], cpu=platform.machine(),
                executable=sha256(exe.read_bytes()).hexdigest(), sources=pin())
    dest.mkdir(parents=True, exist_ok=True)
    path = dest/f"{group}-{turn}.jsonl"
    with path.open("x", encoding="ascii") as f:
        print(json.dumps(head, separators=(",", ":")), file=f, flush=True)
        for i, (name, n, order) in enumerate(plan(group,turn),1):
            argument = seed(turn,name)
            start, answer = reference(name, argument, n)
            elapsed = [trial(k, exe, node, name, argument, n, answer) for k in order]
            row = [name, argument, n, start, answer, order, elapsed]
            print(json.dumps(row, separators=(",", ":")), file=f, flush=True)
            print(group, turn, i, name, n, flush=True)
    return path


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("group", choices=SIZES)
    ap.add_argument("turn", type=int, choices=(1,2))
    ap.add_argument("dest", type=Path)
    ap.add_argument("executable", type=Path)
    args = ap.parse_args()
    print(record(args.group, args.turn, args.dest, args.executable.resolve()))
