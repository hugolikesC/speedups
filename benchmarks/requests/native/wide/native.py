"""Build and exercise the checked native engines from a trusted checkout."""
from __future__ import annotations

import argparse
from importlib import util
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
PREV = HERE.parent
sys.path.insert(0, str(PREV))
import trial as prior
from trial import t

CHALLENGERS = ("A", "B", "D", "E")
SOURCES = {"NativeDirect": "../direct", "Masked": "../masked", **{k: k for k in CHALLENGERS}}
WITHDRAWN = {}


def compile_one(root, label):
    base = HERE / SOURCES[label]
    directory = root / label
    directory.mkdir(parents=True)
    (directory / "queries.c").write_bytes((base / "queries.c").read_bytes())
    helper = PREV / ("direct" if label == "NativeDirect" else "masked") / "build.py"
    copy = directory / "build.py"
    copy.write_bytes(helper.read_bytes())
    spec = util.spec_from_file_location("_wide_build_" + label, copy)
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build(directory / "lib")


def factories(root, labels=None):
    labels = list(SOURCES if labels is None else labels)
    makers, builds, types = {}, {}, set()
    for name in labels:
        if name in WITHDRAWN:
            continue
        start = perf_counter_ns()
        binary = compile_one(root, name)
        built = perf_counter_ns()
        make = prior.load(binary, "wide_" + name)
        loaded = perf_counter_ns()
        engine = make((91,), 2, lambda q, read, ask: ask(0) if q else read(0))
        t.need(type(engine) not in types and engine.apply({0: 9}, (1, 0)) == (9, 9), name)
        types.add(type(engine))
        makers[name] = make
        builds[name] = dict(build_ns=built-start, load_ns=loaded-built,
                            binary_sha256=t.digest(binary.read_bytes()))
    for name in WITHDRAWN:
        if name in labels:
            makers[name] = makers["Masked"]
    return makers, builds


def audit(root, names):
    python = [sys.executable, "-I", "-S", "-B", "-X", "dev", "-bb"]
    for name in names:
        if name in WITHDRAWN:
            continue
        print("Auditing", name, flush=True)
        binary = compile_one(root, name)
        if name in CHALLENGERS:
            subprocess.run([*python, HERE / name / "check.py", binary], check=True)
        subprocess.run([*python, PREV / "audit/check.py", "--module", binary], check=True)
        make = prior.load(binary, "wide_" + name)
        print("wide", t.module(HERE, "G/audit.py").exercise(make))
        t.module(PREV, "review/check_edges.py").exercise(make)
        print("earlier", t.module(PREV.parent, "verification/review.py").check(make), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("methods", nargs="*")
    args = parser.parse_args()
    if not __debug__ or not set(args.methods) <= SOURCES.keys():
        parser.error("enable checks and select known methods")
    with TemporaryDirectory() as tmp:
        audit(Path(tmp), args.methods or list(SOURCES))


if __name__ == "__main__":
    main()
