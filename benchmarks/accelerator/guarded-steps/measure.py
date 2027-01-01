"""Time all three methods in shuffled blocks. Inputs are trusted local sources."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
TASKS = HERE / "programs"
sys.path[:0] = [str(HERE), str(TASKS)]
from skip import run_steps, step_report

NAMES = tuple(f"{a}{j}" for a in "abc" for j in range(1, 9))
SIZES = (8, 4096, 1000000)
SEEDS = (48321701, 93759307)
VERSIONS = ("313", "315")
BUILD = f"{sys.version_info.major}{sys.version_info.minor}"
MODES = ("call", "empty", "prepared")
METHODS = ("ordinary", "specialist", "candidate")
CODE = ("skip.py", "launch.py", "measure.py")
SOURCE = CODE + tuple(f"programs/{k}.py" for k in NAMES)


def fingerprint(paths):
    return {k: sha256((HERE / k).read_bytes()).hexdigest() for k in paths}


def verify_pin(names, path):
    frozen = (HERE / path).read_text(encoding="ascii")
    now = "".join(f"{digest}  {name}\n" for name, digest in fingerprint(names).items())
    if now != frozen:
        raise ValueError(f"measured files differ from {path}")


def seed(turn, name):
    return SEEDS[turn-1] + NAMES.index(name)


def plan(turn, mode):
    random = Random(493079 + MODES.index(mode))
    entries = []
    for name in NAMES:
        for size in SIZES:
            order = []
            for _ in range(3):
                block = list(METHODS)
                random.shuffle(block)
                order.extend(block)
            entries.append((name, size, order if turn == 1 else order[::-1]))
    random.shuffle(entries)
    return entries if turn == 1 else entries[::-1]


def ordinary(step, start, ticks):
    for _ in range(ticks):
        start = step(*start)
    return start


def fields(state, length):
    assert type(state) is tuple and len(state) == length
    assert all(type(x) is int and x.bit_length() <= 256 for x in state)


def correct(got, expected):
    fields(got, len(expected))
    assert got == expected, (got, expected)


def application(name):
    mod = __import__(name)
    assert Path(mod.__file__).resolve() == TASKS / f"{name}.py"
    return mod


def reference(name, turn, n):
    app = application(name)
    initial = app.initial(seed(turn, name))
    assert 2 <= len(initial) <= 12
    fields(initial, len(initial))
    correct(app.initial(seed(turn, name)), initial)
    answer = ordinary(app.step, initial, n)
    fields(answer, len(initial))
    correct(app.control(initial, n), answer)
    report = step_report(app.step, initial, n)
    correct(report.pop("state"), answer)
    assert report["skipped"] + report["ordinary"] == n
    assert report["skipped"] == sum(p*m for s, p, m in report["jumps"])
    end = 0
    for s, p, m in report["jumps"]:
        assert s >= end and min(p, m) > 0 and s+p*m <= n
        end = s+p*m
    return initial, answer, report


def call(app, initial, n, method, answer):
    if method == "ordinary":
        start = perf_counter_ns()
        value = ordinary(app.step, initial, n)
    elif method == "specialist":
        start = perf_counter_ns()
        value = app.control(initial, n)
    else:
        assert method == "candidate"
        start = perf_counter_ns()
        value = run_steps(app.step, initial, n)
    elapsed = perf_counter_ns() - start
    correct(value, answer)
    return elapsed


def launch(prefix, name, argument, n, method, answer, *, prepare=False):
    cmd = [sys.executable, "-IS" if prepare else "-IBS", "-bb", "-X",
           "pycache_prefix=" + str(prefix), str(HERE/"launch.py"), str(HERE),
           str(TASKS), name, str(argument), str(n), method]
    start = perf_counter_ns()
    child = run(cmd, stdout=PIPE, stderr=PIPE)
    elapsed = perf_counter_ns() - start
    assert not child.returncode and not child.stderr, (name, method, n, child.stderr)
    assert child.stdout == (repr(answer)+"\n").encode("ascii"), (name, method, n, child.stdout, answer)
    return elapsed


def warm(prefix, turn):
    for name in NAMES:
        other = 3-turn
        argument = seed(other, name)
        n = 512
        app = application(name)
        answer = ordinary(app.step, app.initial(argument), n)
        for method in METHODS:
            launch(prefix, name, argument, n, method, answer, prepare=True)
    for key in NAMES+("skip",):
        assert len(list(prefix.rglob(key + ".*.pyc"))) == 1, key


def validate():
    verify_pin(CODE, "candidate.sha256")
    verify_pin(SOURCE[len(CODE):], "programs.sha256")
    for key in NAMES:
        for s in (0, 1, 29, 182073, 999999937):
            app = application(key)
            start = app.initial(s)
            for n in (0, 1, 5, 255, 256, 257, 4097, 23001):
                answer = ordinary(app.step, start, n)
                correct(app.control(start, n), answer)
                correct(run_steps(app.step, start, n), answer)
        for n in SIZES:
            for turn in (1, 2):
                reference(key, turn, n)
        print("Checked", key, flush=True)


def record(dest, turn):
    assert BUILD in VERSIONS
    verify_pin(CODE, "candidate.sha256")
    verify_pin(SOURCE[len(CODE):], "programs.sha256")
    path = dest / f"steps-{BUILD}-{turn}.jsonl"
    with TemporaryDirectory() as tmp, path.open("x", encoding="ascii") as out:
        root = Path(tmp)
        head = dict(turn=turn, python=platform.python_version(), system=platform.system(),
                    cpu=platform.machine(), sources=fingerprint(SOURCE))
        print(json.dumps(head, separators=(",", ":")), file=out, flush=True)
        answers = {}
        for mode in MODES:
            if mode != "call":
                (root/mode).mkdir()
            if mode == "prepared":
                warm(root/mode, turn)
            for index, (name, n, order) in enumerate(plan(turn, mode), 1):
                if mode == "call":
                    answers[name, n] = reference(name, turn, n)
                app = application(name)
                start, result, stats = answers[name, n]
                argument = seed(turn, name)
                elapsed = []
                for method in order:
                    if mode == "call":
                        ns = call(app, start, n, method, result)
                    else:
                        ns = launch(root/mode, name, argument, n, method, result)
                    assert type(ns) is int and ns > 0
                    elapsed.append(ns)
                row = [mode, name, argument, n, start, result, stats, order, elapsed]
                print(json.dumps(row, separators=(",", ":")), file=out, flush=True)
                if index % 12 == 0:
                    print(BUILD, turn, mode, index, flush=True)
        assert not list((root/"empty").rglob("*.pyc"))
    return path


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    args = ArgumentParser(description=__doc__)
    args.add_argument("action", choices=("check", "record"))
    args.add_argument("--turn", type=int, choices=(1, 2))
    args.add_argument("--dest", type=Path)
    options = args.parse_args()
    if options.action == "check":
        validate()
    else:
        if not options.turn or not options.dest:
            args.error("record needs --turn and --dest")
        options.dest.mkdir(parents=True, exist_ok=True)
        print(record(options.dest, options.turn))
