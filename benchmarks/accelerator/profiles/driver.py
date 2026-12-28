"""Freeze source and fixture identities, measure or verify profiles in process."""
import argparse
from contextlib import contextmanager
import gc
from hashlib import sha256
from importlib import import_module
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import sysconfig
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases import CASES
import trial as t
from trial import need

COMMIT = "be1db0b9b3d4fd107815440a4cdd51e8c06e6c3d"
PACKAGE = "85634a2ab5639482c26c2a7ddf138312225611e044db75367eab508abe2def0c"
FILES = ("PLAN.md", "driver.py", "cases.py", "trial.py", "tables.py", "check.py")
HASH = "970133"


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def stamp(obj):
    return sha256(wire(obj)).hexdigest()


def save(path, value):
    with path.open("xb") as out:
        out.write(wire(dict(data=value, sha256=stamp(value)))+b"\n")
    print(path.name, stamp(value))


def read(path):
    raw = path.read_bytes()
    value = json.loads(raw)["data"]
    need(raw == wire(dict(data=value, sha256=stamp(value))) + b"\n", "invalid record")
    return value


def sources(directory=None):
    if directory is not None:
        files = {p.name: p.read_bytes() for p in directory.glob("*.py") if p.is_file()}
    else:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_NO_REPLACE_OBJECTS="1",
                   GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0",
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        args = ["git", "archive", "--format=tar", COMMIT, "--", ":(glob)speedups/*.py"]
        out = subprocess.run(args, env=env, cwd=HERE.parents[2], stdout=subprocess.PIPE, check=True)
        with tarfile.open(fileobj=BytesIO(out.stdout), mode="r:") as packed:
            files = {e.name.split("/")[1]: packed.extractfile(e).read() for e in packed
                     if e.isfile() and re.fullmatch(r"speedups/\w+\.py", e.name)}
            need(packed.pax_headers.get("comment") == COMMIT, "wrong commit")
    need(stamp(hashes(files)) == PACKAGE, "package changed")
    return files


def hashes(files):
    return {name: sha256(body).hexdigest() for name, body in files.items()}


@contextmanager
def runtime(files):
    need(stamp(hashes(files)) == PACKAGE and "speedups" not in sys.modules, "wrong runtime")
    with TemporaryDirectory() as temp:
        root = Path(temp)/"speedups"
        root.mkdir()
        for name, body in files.items():
            (root/name).write_bytes(body)
        sys.path.insert(0, str(root.parent))
        try:
            factory = import_module("speedups.accelerator").Accelerator
            tuner = import_module("speedups._tune").Tuned
            import_module("speedups._profile")
            yield factory, tuner
        finally:
            sys.path.pop(0)
            for name in list(sys.modules):
                if name == "speedups" or name.startswith("speedups."):
                    mod = sys.modules.pop(name)
                    need(Path(mod.__file__).resolve().parent == root.resolve(), "wrong package")


def manifest(package):
    need(stamp(package) == PACKAGE, "package pin")
    return dict(commit=COMMIT, package=package, hash_seed=HASH, options=t.OPTIONS, arms=list(t.ARMS),
                scripts=hashes({name: (HERE/name).read_bytes() for name in FILES}),
                cases={case.name: t.describe(case) for case in CASES})


def locked():
    pin = read(HERE/"sources.json")
    need(wire(pin) == wire(manifest(pin["package"])), "different scripts or answers")
    return pin


def validate(record, pin):
    env = record["runtime"]
    need(set(record) == {"lock", "runtime", "rows"} and record["lock"] == stamp(pin)
         and set(env) == {"python", "system", "machine", "seed"} and env["seed"] == HASH
         and re.fullmatch(r"3\.(13|15)\.[0-9]+", env["python"]) and
         env["system"] in ("Linux", "Darwin") and re.fullmatch(r"[A-Za-z0-9._-]+", env["machine"])
         and record["rows"].keys() == pin["cases"].keys(), "identity")
    for case in CASES:
        t.validate(case, pin["cases"][case.name], record["rows"][case.name])
    return env["python"].rsplit(".", 1)[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "check", "measure"):
        mode.add_argument("--"+name, action="store_true")
    for name in ("verify", "replay"):
        mode.add_argument("--"+name, nargs="+", type=Path)
    parser.add_argument("--source", type=Path, help="exported package directory at the pinned commit")
    parser.add_argument("--out", type=Path, metavar="NEW")
    args = parser.parse_args(argv)
    if not __debug__ or not sys.dont_write_bytecode:
        parser.error("use -B without -O")
    if bool(args.out) != args.measure or (args.out and (args.out.exists() or args.out.is_symlink()
                                                       or not args.out.parent.is_dir())):
        parser.error("only --measure requires --out NEW")
    if args.freeze:
        save(HERE/"sources.json", manifest(hashes(sources(args.source))))
        return
    pin = locked()
    paths = args.verify or args.replay or []
    records = [read(path) for path in paths]
    for path, record in zip(paths, records):
        validate(record, pin)
        print("Verified", path.name)
    if args.verify:
        return
    if args.measure:
        need(sys.implementation.name == "cpython" and sys.version_info[:2] in ((3, 13), (3, 15))
             and gc.isenabled() and sys.flags.no_site and not sys.flags.ignore_environment
             and getattr(sys, "_is_gil_enabled", lambda: True)()
             and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1")
             and os.environ.get("PYTHONHASHSEED") == HASH, "use GIL CPython, PYTHONHASHSEED=970133 -B -S")
    with runtime(sources(args.source)) as (factory, tuner):
        if args.replay:
            for path, record in zip(paths, records):
                for case in CASES:
                    t.run(case, factory, tuner, replay=record["rows"][case.name])
                print("Replayed", path.name)
            return
        clock = perf_counter_ns if args.measure else None
        rows = {case.name: t.run(case, factory, tuner, clock=clock) for case in CASES}
    if args.check:
        print("All jobs and profile round trips passed without a timer")
        return
    env = dict(python=platform.python_version(), system=platform.system(),
               machine=platform.machine(), seed=HASH)
    result = dict(lock=stamp(pin), runtime=env, rows=rows)
    validate(result, locked())
    save(args.out, result)


if __name__ == "__main__":
    main()
