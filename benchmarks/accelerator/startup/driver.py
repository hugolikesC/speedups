"""Register and compare the first reply from fresh, isolated Python processes."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import py_compile
import re
from select import select
from subprocess import PIPE, Popen, run
import sys
import sysconfig
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import protocol as p
from protocol import mark, need, wire

FILES = ("PLAN.md", "driver.py", "worker.py", "protocol.py", "tables.py", "check.py")
COMMITS = {
    "M": "56871298ce456e170d211f638d7f6afc372f2138",
    "T": "cf4c1469c532f4f8c9d19a4b9643ad40b4b1e4a1",
}
DIGESTS = {
    "M": "a95961d4e9bc9fd67c36eaa657ff2ab8953ff12463ea283fee863512e2f6771e",
    "T": "d90be52afb4b2bb033d377d99362554f3a7d4d0b5a2542ddd4b44343d4277f3c",
}


def save(path, obj):
    with path.open("xb") as out:
        out.write(wire(dict(data=obj, sha256=mark(obj))) + b"\n")
    print(path.name, mark(obj))


def read(path):
    raw = path.read_bytes()
    obj = json.loads(raw)["data"]
    need(wire(dict(data=obj, sha256=mark(obj))) + b"\n" == raw, "record changed")
    return obj


def hashes(files):
    return {name: sha256(data).hexdigest() for name, data in files.items()}


def export(repo, arm, source):
    commit = COMMITS[arm]
    if source:
        files = {f.name: f.read_bytes() for f in source.glob("*.py") if f.is_file()}
    else:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_NO_REPLACE_OBJECTS="1",
                   GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0",
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        command = ["git", "archive", "--format=tar", commit, "--", ":(glob)speedups/*.py"]
        data = run(command, env=env, cwd=repo, stdout=PIPE, check=True).stdout
        with tarfile.open(fileobj=BytesIO(data), mode="r:") as archive:
            need(archive.pax_headers.get("comment") == commit, "wrong commit")
            files = {Path(e.name).name: archive.extractfile(e).read() for e in archive
                     if e.isfile() and re.fullmatch(r"speedups/\w+\.py", e.name)}
    need(mark(hashes(files)) == DIGESTS[arm], "package mismatch for " + arm)
    return files


def packages(args):
    return {"M": export(args.repo, "M", args.new_source),
            "T": export(args.repo, "T", args.old_source)}


def manifest(packages):
    need({k: mark(v) for k, v in packages.items()} == DIGESTS, "package lock")
    return dict(version=p.VERSION, commits=COMMITS, packages=packages,
                sources=hashes({k: (HERE/k).read_bytes() for k in FILES}),
                hash_seed=p.HASHSEED, cases=p.describe(), schedule=list(p.schedule()))


def locked():
    pin = read(HERE/"sources.json")
    need(wire(pin) == wire(manifest(pin["packages"])), "changed study")
    return pin


@contextmanager
def prepare(pin, copies):
    need({k: hashes(v) for k, v in copies.items()} == pin["packages"], "different sources")
    worker = (HERE/"worker.py").read_bytes()
    need(sha256(worker).hexdigest() == pin["sources"]["worker.py"], "different worker")
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()
        pool = tmp/"input"
        pool.mkdir()
        expected = {}
        for name in p.CASES:
            for seed in p.HELD + p.TRAIN:
                items = p.inputs(name, seed)
                encoded = p.encode(items)
                info = pin["cases"][name]["jobs"][str(seed)]
                need(sha256(encoded).hexdigest() == info["file"] and mark(items) == info["items"],
                     "input drift")
                (pool/f"{name}.{seed}").write_bytes(encoded)
                if seed in p.HELD:
                    result = p.answer(name, items)
                    need(mark(result) == info["reply"], "unexpected oracle output")
                    expected[name, seed] = result
        for mode in p.MODES:
            for which, package in copies.items():
                folder = tmp/mode/which
                target = folder/"speedups"
                target.mkdir(parents=True)
                (folder/"worker.py").write_bytes(worker)
                for name, body in package.items():
                    path = target/name
                    path.write_bytes(body)
                    if mode == "bytecode":
                        py_compile.compile(str(path), doraise=True, optimize=0,
                                           invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
                need(len(list(target.rglob("*.pyc"))) == (len(package) if mode == "bytecode" else 0),
                     "bytecode files")
        yield tmp, expected


def capture(folder, argv, measure):
    """Time launch to the signal. Hold the worker until the end reading."""
    cmd = [sys.executable, "-s", "-S", "-B", "-X", "utf8", "worker.py", *argv]
    env = dict(PATH=os.defpath, LC_ALL="C", PYTHONHASHSEED=p.HASHSEED)
    clock = perf_counter_ns if measure else lambda: 0
    begin = clock()
    with Popen(cmd, cwd=folder, env=env, stdin=PIPE, stdout=PIPE, stderr=PIPE, bufsize=0) as child:
        try:
            if not select([child.stdout], [], [], 60)[0]:
                raise TimeoutError("worker did not answer")
            ready = child.stdout.read(1)
            elapsed = clock() - begin
            data, error = child.communicate(b"+", timeout=60)
        except BaseException:
            child.kill()
            child.communicate()
            raise
    if ready != b"!" or child.returncode or error:
        sys.stderr.buffer.write(error)
        raise ValueError("child process failed")
    version, seed, obs = json.loads(data)
    need(version == platform.python_version() and seed == p.HASHSEED, "child runtime")
    obs["process"] = elapsed
    return obs


def script(receipt):
    return ",".join(map(str, [receipt["elapsed"], *(n for row in receipt["log"] for n in row[3])]))


def trial(work, pin, spec, arm, *, measure=False, saved=None):
    tmp, expected = work
    mode, name, seed = spec["mode"], spec["case"], spec["seed"]
    folder = tmp/mode/("T" if arm == "T" else "M")
    paths = [f"../../input/{name}.{s}" for s in (seed, *p.TRAIN)]
    control = "measure" if measure else "check"
    if not measure and arm == "T":
        if saved:
            control = script(saved["training"])
        else:
            # Synthetic training clocks for check mode exercise both possible choices.
            cost = 200 if mode == "source" else 40
            control = ",".join(map(str, [10000, *(([100]*4 + [cost]*4)*2)]))
    obs = capture(folder, [arm, p.CASES[name][0], mode, *paths, control], measure)
    result = obs["reply"]
    need(type(result) is list and tuple(result) == expected[name, seed], "incomplete or wrong answer")
    obs["reply"] = mark(result)
    if measure:
        p.observation(pin, spec, arm, obs)
    else:
        jobs = pin["cases"][name]["jobs"]
        need(obs["arm"] == arm and all(obs[k] == 0 for k in ("process", "read", "imports", "setup", "run"))
             and obs["items"] == jobs[str(seed)]["items"] and obs["reply"] == jobs[str(seed)]["reply"],
             "unexpected dry run")
        if arm == "T":
            receipt = obs["training"]
            p.calibration(receipt, jobs, receipt["elapsed"]+1)
            if saved:
                need(wire(receipt) == wire(saved["training"]), "training replay differs")
            else:
                want = "reference" if mode == "source" else "configured"
                need(receipt["choice"] == want, "synthetic clock drift")
        else:
            need(obs["training"] is None, "unexpected fit")
    return obs


def execute(work, pin, *, measure=False, replay=None):
    blocks = []
    for i, spec in enumerate(pin["schedule"]):
        if not measure and replay is None and (spec["seed"] != p.HELD[0] or spec["row"] != 0):
            continue
        observations = []
        for j, arm in enumerate(spec["order"]):
            saved = replay["blocks"][i]["observations"][j] if replay else None
            observations.append(trial(work, pin, spec, arm, measure=measure, saved=saved))
        blocks.append(dict(spec=spec, observations=observations))
        if measure and (i+1) % (4*len(p.CASES)) == 0:
            print("Completed", spec["mode"], "seed", spec["seed"], flush=True)
    return blocks


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("check", "measure", "freeze"):
        mode.add_argument("--"+name, action="store_true")
    for name in ("verify", "replay"):
        mode.add_argument("--"+name, nargs="+", type=Path)
    parser.add_argument("--repo", type=Path, default=HERE.parents[2], help="local Git checkout")
    parser.add_argument("--new-source", type=Path, help="exported M package directory")
    parser.add_argument("--old-source", type=Path, help="exported T package directory")
    parser.add_argument("--out", type=Path, metavar="NEW")
    args = parser.parse_args(argv)
    if not __debug__ or not sys.dont_write_bytecode:
        parser.error("use -B without -O")
    if bool(args.out) != args.measure or (args.out and (args.out.exists() or args.out.is_symlink()
                                                        or not args.out.parent.is_dir())):
        parser.error("--measure requires --out NEW")
    if args.freeze:
        copies = packages(args)
        save(HERE/"sources.json", manifest({k: hashes(v) for k, v in copies.items()}))
        return
    pin = locked()
    files = args.verify or args.replay or []
    records = [read(path) for path in files]
    for path, record in zip(files, records):
        p.validate(record, pin)
        print("Verified", path.name, flush=True)
    if args.verify:
        return
    env = dict(python=platform.python_version(), os=platform.system(),
               machine=platform.machine(), seed=p.HASHSEED)
    need(env["os"] in ("Darwin", "Linux") and sys.implementation.name == "cpython" and
         getattr(sys, "_is_gil_enabled", lambda: True)() and
         sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1"), "regular GIL CPython required")
    if args.measure:
        need(sys.version_info[:2] in ((3, 13), (3, 15)) and sys.flags.no_site,
             "use Python 3.13 or 3.15 with -B -S")
    with prepare(pin, packages(args)) as work:
        if args.replay:
            for path, record in zip(files, records):
                execute(work, pin, replay=record)
                print("Replayed", path.name, flush=True)
            return
        blocks = execute(work, pin, measure=args.measure)
    if args.check:
        print("Verified both bytecode conditions, all cases and both tuning choices without timings")
        return
    record = dict(runtime=env, lock=mark(pin), blocks=blocks)
    p.validate(record, locked())
    save(args.out, record)


if __name__ == "__main__":
    main()
