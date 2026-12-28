"""Register, measure, verify and replay complete stream jobs."""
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
from examples import TASKS
import protocol as p
from protocol import need

COMMIT = "c2f47a1696e646292418e141904b96da8d366939"
PACKAGE = "f78e09f0f828d45c325920e72010fbea12f98676c2d6f10c790f8e352054d3b8"
FILES = ("PLAN.md", "driver.py", "examples.py", "protocol.py", "tables.py", "check.py")
HASH = "591703"


def wire(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def mark(obj):
    return sha256(wire(obj)).hexdigest()


def save(path, data):
    with path.open("xb") as stream:
        stream.write(wire(dict(data=data, sha256=mark(data))) + b"\n")
    print(path.name, mark(data))


def read(path):
    raw = path.read_bytes()
    obj = json.loads(raw)["data"]
    need(wire(dict(data=obj, sha256=mark(obj)))+b"\n" == raw, "record changed")
    return obj


def hashes(files):
    return {key: sha256(body).hexdigest() for key, body in files.items()}


def sources(source=None):
    if source:
        files = {f.name: f.read_bytes() for f in source.glob("*.py") if f.is_file()}
        files["fused.c"] = (source/"fused.c").read_bytes()
    else:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_NO_REPLACE_OBJECTS="1",
                   GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0",
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        command = ["git", "archive", "--format=tar", COMMIT, "--",
                   ":(glob)speedups/*.py", "speedups/fused.c"]
        out = subprocess.run(command, env=env, cwd=HERE.parents[2], stdout=subprocess.PIPE, check=True)
        with tarfile.open(fileobj=BytesIO(out.stdout), mode="r:") as packed:
            files = {e.name.split("/")[1]: packed.extractfile(e).read() for e in packed
                     if e.isfile() and re.fullmatch(r"speedups/(\w+\.py|fused\.c)", e.name)}
            need(packed.pax_headers.get("comment") == COMMIT, "wrong commit")
    need(mark(hashes(files)) == PACKAGE, "different package")
    return files


@contextmanager
def runtime(files):
    need("speedups" not in sys.modules and mark(hashes(files)) == PACKAGE, "wrong runtime")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()/"speedups"
        folder.mkdir()
        for name, body in files.items():
            (folder/name).write_bytes(body)
        sys.path.insert(0, str(folder.parent))
        try:
            yield import_module("speedups.accelerator").Accelerator
        finally:
            sys.path.pop(0)
            for name in list(sys.modules):
                if name == "speedups" or name.startswith("speedups."):
                    mod = sys.modules.pop(name)
                    need(Path(mod.__file__).resolve().parent == folder, "package drift")


def manifest(package):
    need(mark(package) == PACKAGE, "wrong package hashes")
    return dict(commit=COMMIT, package=package, version=p.VERSION, seed=HASH, guards=p.OPTIONS,
                sources=hashes({k: (HERE/k).read_bytes() for k in FILES}),
                tasks={task.name: p.describe(task) for task in TASKS})


def locked():
    saved = read(HERE/"sources.json")
    need(wire(saved) == wire(manifest(saved["package"])), "changed study")
    return saved


def tasks(native):
    return [task for task in TASKS if not native or task.integers]


def validate(record, pin):
    env = record["runtime"]
    need(set(record) == {"freeze", "runtime", "portable", "native"} and record["freeze"] == mark(pin)
         and set(env) == {"python", "os", "machine", "seed"} and env["seed"] == HASH
         and re.fullmatch(r"3\.(13|15)\.[0-9]+", env["python"])
         and re.fullmatch(r"[a-zA-Z0-9._-]{1,32}", env["machine"])
         and env["os"] in ("Darwin", "Linux"), "record identity")
    for backend in ("portable", "native"):
        section = record[backend]
        if backend == "native":
            if section is None:
                continue
            need(set(section) == {"binary", "size", "build", "load", "rows"}
                 and re.fullmatch("[0-9a-f]{64}", section["binary"])
                 and all(p.positive(section[k]) for k in ("size", "build", "load")), "native setup")
        else:
            need(set(section) == {"rows"}, "portable section")
        selected = tasks(backend == "native")
        need(set(section["rows"]) == {t.name for t in selected}, "case coverage")
        for task in selected:
            p.validate(task, pin["tasks"][task.name], section["rows"][task.name])
    return env["python"].rsplit(".", 1)[0]


def execute(factory, native, pin, *, clock=None, replay=None):
    def batch(engine, label):
        rows = {}
        for task in tasks(label == "native"):
            saved = replay[label]["rows"][task.name] if replay else None
            rows[task.name] = p.exercise(task, engine, pin["tasks"][task.name], clock=clock, replay=saved)
        return rows

    result = dict(freeze=mark(pin), portable={"rows": batch(factory(), "portable")}, native=None)
    if native:
        tick = clock if clock is not None else lambda: 0
        compiler = import_module("speedups.fastprogram")
        with TemporaryDirectory() as tmp:
            start = tick()
            binary = compiler.build(tmp)
            build = tick()-start
            start = tick()
            engine = factory.from_native(program_path=binary)
            load = tick()-start
            need(engine.integers(abs, abs).backend == "native", "missing native program")
            result["native"] = dict(binary=sha256(binary.read_bytes()).hexdigest(),
                                    size=binary.stat().st_size, build=build, load=load,
                                    rows=batch(engine, "native"))
    return result


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = cli.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "check", "measure"):
        mode.add_argument("--"+name, action="store_true")
    for name in ("verify", "replay"):
        mode.add_argument("--"+name, nargs="+", type=Path)
    cli.add_argument("--native", action="store_true", help="also build and test the integer backend")
    cli.add_argument("--source", type=Path, help="exported pinned package directory")
    cli.add_argument("--out", type=Path, metavar="NEW")
    args = cli.parse_args(argv)
    if not __debug__ or not sys.dont_write_bytecode:
        cli.error("use -B without -O")
    if bool(args.out) != args.measure or (args.out and (args.out.exists() or args.out.is_symlink()
                                                       or not args.out.parent.is_dir())):
        cli.error("--measure requires --out NEW")
    if args.native and not (args.measure or args.check):
        cli.error("--native applies to --measure and --check only")
    if args.freeze:
        save(HERE/"sources.json", manifest(hashes(sources(args.source))))
        return
    pin = locked()
    paths = args.verify or args.replay or []
    records = [read(f) for f in paths]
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
             and os.environ.get("PYTHONHASHSEED") == HASH, "use GIL CPython, PYTHONHASHSEED=591703 -B -S")
    with runtime(sources(args.source)) as factory:
        if args.replay:
            for path, record in zip(paths, records):
                execute(factory, record["native"] is not None, pin, replay=record)
                print("Replayed", path.name)
            return
        result = execute(factory, args.native, pin, clock=perf_counter_ns if args.measure else None)
    if args.check:
        print("Training streams agree on every enabled route")
        return
    result["runtime"] = dict(python=platform.python_version(), os=platform.system(),
                             machine=platform.machine(), seed=HASH)
    validate(result, locked())
    save(args.out, result)


if __name__ == "__main__":
    main()
