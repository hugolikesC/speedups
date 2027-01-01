"""Measure complete command launches and verify the exact result of every request."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import PIPE, Popen, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from applications import NAMES, KINDS, OLD, load, mixed, pack, expected

GROUPS = ("One", "Six", "Small", "Large", "Full")
METHODS = ("Standard", "Together", "Python", "Two", "Concurrent", "Three")
SIZES = dict(One=1, Six=6, Small=32, Large=32, Full=128)
BLOCKS = 3
PROGRAMS = {
    "original": "31a1c90333b28a076082d21d91f3a7b63efc9350f57e32d95b6024fa29fbe8b8",
    "standard": "34bf698862d70ef4719a42ca0ad75d15bd3ba925ad99dd30edc3091caca3d506",
    "together": "d56ed117d183a69cfb1f72d1ab3469f4e8bda832f40fbff0320c647f50ae23c9",
    "curve": "6523546f18711a1e2053969f21b0a5cc7518725d17454e21fee3eae99b2656d2",
}


def plans(turn):
    tasks = []
    for group in GROUPS:
        for j, name in enumerate(NAMES):
            seed = 591049+j
            count = SIZES[group]
            if group == "One":
                app = load(OLD / "new" / name / "workload.py")
                row = next(job for job in app.generate(seed, 12) if job[0] == KINDS[j%4])
                jobs = (row,)
                labels = ("Standard", "Together", "Python", "Original")
            else:
                jobs = mixed(name, seed, count, group in ("Large", "Full"))
                assert len(jobs) == count and set(v[0] for v in jobs) == set(KINDS)
                labels = METHODS
            answers = expected(name, jobs)
            assert len(answers) == count
            inputs, outputs = list(map(pack, jobs)), list(map(pack, answers))
            meta = [group, name, seed, count, sha256(b"".join(inputs)).hexdigest(),
                    sha256(b"".join(outputs)).hexdigest()]
            rand = Random(94137+len(tasks))
            order = []
            for _ in range(BLOCKS):
                block = list(labels)
                rand.shuffle(block)
                order.extend(block)
            if turn == 2:
                order.reverse()
            tasks.append((meta, jobs, inputs, outputs, order))
    assert len(tasks) == 120
    Random(508888).shuffle(tasks)
    return tasks if turn == 1 else tasks[::-1]


def prepare(folder, programs, python, jobs, inputs, outputs):
    def part(label, names, bare=False):
        indices = [i for i, v in enumerate(jobs) if v[0] in names]
        path = folder / f"{label}.jsonl"
        path.write_bytes(b"".join(pack(jobs[i][2]) if bare else inputs[i] for i in indices))
        return str(path), indices

    path, ids = part("all", KINDS)
    full = [([programs["together"], path], ids)]
    commands = {"Standard": [([programs["standard"], path], ids)], "Together": full,
                "Python": [([python, "-IB", "-bb", str(HERE/"python_packet.py"), path], ids)]}
    if len(jobs) == 1:
        commands["Original"] = [([programs["original"], path], ids)]
    else:
        old, old_ids = part("original", KINDS[:4])
        new, new_ids = part("new", KINDS[4:])
        curve, curve_ids = part("curve", ("curve",), True)
        rounded, round_ids = part("rounded", ("rounded",))
        primary = ([programs["original"], old], old_ids)
        split = [primary, ([programs["together"], new], new_ids)]
        commands["Two"] = commands["Concurrent"] = split
        commands["Three"] = [primary, ([programs["curve"], "--batch", curve], curve_ids),
                             ([programs["together"], rounded], round_ids)]
    for entries in commands.values():
        assert sorted(idx for _, indices in entries for idx in indices) == list(range(len(outputs)))
    return commands


def timed(commands, concurrent, expected):
    if concurrent:
        # Both processes are started before collecting their independent pipes.
        procs = []
        try:
            t = perf_counter_ns()
            for cmd, _ in commands:
                procs.append(Popen(cmd, stdout=PIPE, stderr=PIPE))
            arrived = [proc.communicate(timeout=35) for proc in procs]
            elapsed = perf_counter_ns()-t
            statuses = [proc.returncode for proc in procs]
        finally:
            for proc in procs:
                if proc.poll() is None:
                    proc.kill()
                    proc.communicate()
    else:
        t = perf_counter_ns()
        results = [run(cmd, stdout=PIPE, stderr=PIPE, timeout=35) for cmd, _ in commands]
        elapsed = perf_counter_ns()-t
        arrived = [(p.stdout, p.stderr) for p in results]
        statuses = [p.returncode for p in results]
    merged = [None]*len(expected)
    for status, (out, errors), (cmd, indices) in zip(statuses, arrived, commands, strict=True):
        assert status == 0 and not errors, (Path(cmd[0]).name, status, errors[:400])
        assert out == b"".join(expected[i] for i in indices), (Path(cmd[0]).name, out[:200])
        for i, value in zip(indices, out.splitlines(keepends=True), strict=True):
            merged[i] = value
    assert merged == expected
    return elapsed


def record(turn, paths, python, dest, smoke=False):
    binaries = {k: sha256(Path(path).read_bytes()).hexdigest() for k, path in paths.items()}
    assert binaries == PROGRAMS, binaries
    version = run([python, "-IB", "-c", "import sys, importlib.metadata as m; "
                   "print(sys.version.split()[0],m.version('speedups-lab'))"], stdout=PIPE, check=True)
    pair = version.stdout.decode("ascii").split()
    assert pair[1] == "0.29.0" and pair[0].startswith("3.13." if turn == 1 else "3.15.")
    head = dict(turn=turn, system=platform.system(), machine=platform.machine(), binaries=binaries,
                python=pair, script=sha256((HERE/"python_packet.py").read_bytes()).hexdigest())
    tasks = plans(turn)
    complete = set()
    with dest.open("x", encoding="ascii") as out, TemporaryDirectory() as temp:
        print(json.dumps(head, separators=(",", ":")), file=out, flush=True)
        for spec, jobs, inputs, answers, order in tasks:
            if smoke:
                if spec[0] in complete:
                    continue
                complete.add(spec[0])
                order = order[:len(order)//BLOCKS]
            commands = prepare(Path(temp), paths, python, jobs, inputs, answers)
            times = [timed(commands[k], k == "Concurrent", answers) for k in order]
            print(json.dumps([spec, times], separators=(",", ":")), file=out, flush=True)
    print("Smoke" if smoke else "Measured", "pass", turn, flush=True)


def replay(turn):
    lines = (HERE/"measurements"/f"launch-{turn}.jsonl").read_bytes().splitlines()
    head = json.loads(lines[0])
    assert head["turn"] == turn and head["system"] == "Darwin" and head["machine"] == "arm64"
    assert head["binaries"] == PROGRAMS and len(lines) == 121
    assert head["python"][1] == "0.29.0" and head["python"][0].startswith("3.13." if turn == 1 else "3.15.")
    assert head["script"] == sha256((HERE/"python_packet.py").read_bytes()).hexdigest()
    values = {}
    for line, task in zip(lines[1:], plans(turn), strict=True):
        spec, times = json.loads(line)
        meta, _, _, _, order = task
        assert meta == spec and len(times) == len(order)
        assert all(type(v) is int and v > 0 for v in times)
        values[spec[0], spec[1]] = {k: median(v for v, name in zip(times, order) if name == k)
                                    for k in set(order)}
    assert len(values) == 120
    return values


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    for name in PROGRAMS:
        p.add_argument("--"+name, required=True)
    p.add_argument("--python", required=True)
    p.add_argument("--dest", required=True, type=Path)
    p.add_argument("--turn", required=True, type=int, choices=(1, 2))
    p.add_argument("--smoke", action="store_true")
    a = p.parse_args()
    record(a.turn, {k: getattr(a, k) for k in PROGRAMS}, a.python, a.dest, a.smoke)
