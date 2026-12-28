"""Build the checked flat-object writers side by side and test their shared contract."""
from __future__ import annotations

import argparse
from importlib import util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import trial as first
from trial import t

SOURCES = {"A": "A", "B": "B", "Reuse": "reuse", "Strings": "strings", "Joint": "joint"}
METHODS = (*first.CONTROLS, *SOURCES)


def build_one(root, label):
    """Use identical flags by building each variant as A in its own temporary directory."""
    directory = root / label
    source = directory / "A"
    source.mkdir(parents=True)
    (source / "objects.c").write_bytes((BASE / SOURCES[label] / "objects.c").read_bytes())
    script = directory / "build.py"
    script.write_bytes((BASE / "build.py").read_bytes())
    spec = util.spec_from_file_location("_builder_" + label, script)
    builder = util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    return builder.build("A", directory / "lib")


def load(binary, label):
    spec = util.spec_from_file_location(label + "._fastobjects", binary)
    ext = util.module_from_spec(spec)
    spec.loader.exec_module(ext)
    t.need(Path(ext.__file__).resolve() == binary.resolve(), "extension path")
    return ext.make


def factories(root):
    factories, builds, types = {}, {}, set()
    for label in SOURCES:
        start = perf_counter_ns()
        binary = build_one(root, label)
        compiled = perf_counter_ns()
        make = load(binary, label)
        ready = perf_counter_ns()
        writer = make()
        t.need(type(writer) not in types and writer.encode({"b": False}) == b'{"b":false}', label)
        types.add(type(writer))
        factories[label] = make
        builds[label] = dict(build_ns=compiled-start, load_ns=ready-compiled,
                             binary_sha256=t.digest(binary.read_bytes()))
    return factories, builds


def methods(root):
    import orjson
    import ujson
    for lib in orjson, ujson:
        t.need(lib.__version__ == first.EXTERNAL[lib.__name__], lib.__name__)
    writers, builds = factories(root)
    standard = json.JSONEncoder(ensure_ascii=False, allow_nan=False,
                                check_circular=False, separators=(",", ":")).encode
    ultra = ujson.dumps

    def standard_bytes(record):
        return standard(record).encode("utf-8")

    def ultra_bytes(record):
        return ultra(record, ensure_ascii=False, escape_forward_slashes=False).encode("utf-8")

    direct = {"json": standard_bytes, "orjson": orjson.dumps, "ujson": ultra_bytes}

    def bind(label):
        if label in direct:
            return direct[label]
        return writers[label]().encode
    return bind, builds


def audit(root, names):
    py = [sys.executable, "-I", "-S", "-B", "-bb", "-X", "dev"]
    exercise = t.module(BASE, "G/audit.py").exercise
    baseline = None
    for name in names:
        print("Auditing", name, flush=True)
        binary = build_one(root, name)
        subprocess.run([*py, BASE / SOURCES[name] / "check.py", binary], check=True)
        subprocess.run([*py, BASE / "edges/check.py", binary], check=True)
        summary = exercise(load(binary, name))
        if baseline is None:
            baseline = summary
        t.need(summary == baseline, "audit counts")
        print(name, summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    if not __debug__ or not set(args.names) <= SOURCES.keys():
        parser.error("specify valid labels and enable assertions")
    with TemporaryDirectory() as folder:
        audit(Path(folder), args.names or SOURCES)
