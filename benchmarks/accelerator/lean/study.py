"""A new seven-method registration for the existing no-install controller."""
from hashlib import sha256
from pathlib import Path
import re
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRIOR = HERE.parent / "no-install"
FORMAT = "lean-1"
FILES = ("PLAN.md", "check.py", "driver.py", "study.py", "tables.py", "worker.py")
REUSE = {
    "driver.py": "2cca0a76a2af7d3ce6e22b7429e97a960759a2ab57d297ff859a1a21bcc77e66",
    "schema.py": "bc04081a205968b3ab5c24d9fc7b3cece9dfb2ca2c632a12fd492da1cee4fe02",
    "sources.json": "6d28262792afb47864c29bf31b880aca996d9cd41c1ce3cc6e3cfee62e3ca20a",
    "worker.py": "7b62b1d3bd17ada123270fd201aecf652a1de6bcf1ef9c811092911b4cd83982",
    "tables.py": "5666d100d8d465a08edf328c4a49b01a17c8fdd5d65f4ac52aaf057665200c71",
}
NEW = {
    "blocks/speedups_blocks.py": "cf242e357248bce68a64a8cebd9e42dedaafec6cfcafa94e40bf16daf706b82e",
    "lean-native/lean_native_from_wheel.py": "fa987e04872d4cd5e521f76c5c597a22dd3e0df76b50baff8d73989efb1afce9",
}


def component(name):
    """Load the pinned sibling source in its own namespace, without a bytecode cache."""
    path = PRIOR / name
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != REUSE[name]:
        raise ValueError("different no-install " + name)
    module = ModuleType("_prior_" + name[:-3])
    module.__file__ = str(path)
    previous = sys.path[:]
    if name != "schema.py":
        # Both sibling scripts import schema. Give them the checked source instance.
        if "schema" in sys.modules:
            raise ValueError("use a fresh interpreter")
        sys.modules["schema"] = prior
    try:
        exec(compile(raw, str(path), "exec"), vars(module))
    finally:
        sys.path[:] = previous
        if name != "schema.py":
            del sys.modules["schema"]
    return module


prior = component("schema.py")
checked, materialize = prior.checked, prior.materialize
need, wire, stamp, read, write = prior.need, prior.wire, prior.stamp, prior.read, prior.write
CASES, BUILDS, CLOCKS = prior.CASES, prior.BUILDS, prior.CLOCKS
MODULES = dict(prior.MODULES, Blocks=["speedups_blocks"], LeanNative=["lean_native_from_wheel"])
METHODS = tuple(MODULES)
CANDIDATES = {"Blocks": "File", "LeanNative": "Native"}
EXTRA = tuple(100000000 + int(stamp((FORMAT, "extra", i))[:8], 16) % 900000000 for i in (0, 1))
SEEDS = prior.base.SEEDS + EXTRA


def schedule(jobs):
    by_case = {(j["seed"], j["n"], j["shape"]): j for j in jobs}
    for i, seed in enumerate(SEEDS):
        for n, shape in sorted(CASES, key=lambda case: stamp((FORMAT, "job", seed, case))):
            job = by_case.get((seed, n, shape))
            if job is None:
                need(seed in EXTRA, "missing historical input")
                job = dict(n=n, shape=shape, seed=seed, k=n if shape == "Unique" else min(128, n//16))
                raw, answer = prior.base.material(job)
                job.update(input=prior.base.digest(raw), answer=answer)
            arms = sorted(METHODS, key=lambda m: stamp((FORMAT, "arm", n, shape, m)))
            order = [arms[(i+j) % 7] for j in (0, 1, 6, 2, 5, 3, 4)]
            yield dict(job, orders={"313": order, "315": order[::-1]})


def manifest():
    for name, expected in REUSE.items():
        checked(PRIOR / name, expected)
    origin = read(PRIOR / "sources.json")
    for name, expected in origin["catalogue"].items():
        checked(prior.PRIOR / name, expected)
    scripts = {**origin["scripts"], **NEW}
    for name, expected in scripts.items():
        checked(ROOT / "examples" / name, expected)
    jobs = list(schedule(origin["jobs"]))
    need(len({job["input"] for job in jobs}) == 28, "catalogue size or duplicate")
    return dict(format=FORMAT, revision=origin["revision"], files={
        name: prior.base.digest((HERE / name).read_bytes()) for name in FILES},
        reuse=REUSE, catalogue=origin["catalogue"], scripts=scripts, wheels=origin["wheels"], jobs=jobs)


def locked(*, regenerate=False):
    pin = read(HERE / "sources.json")
    need(wire(manifest()) == wire(pin), "source or schedule drift")
    if regenerate:
        materialize(pin)
    return pin


def observation(job, method, row, *, measure=True):
    need(type(row) is dict and set(row) == {*CLOCKS, "input", "answer", "n", "method", "modules"}
         and row["method"] == method and row["modules"] == MODULES[method]
         and type(row["n"]) is int and row["n"] == job["n"]
         and row["input"] == job["input"] and row["answer"] == job["answer"], "worker or result")
    inactive = {"setup"} if method in ("Direct", "Keys") else set()
    if method not in ("Native", "LeanNative"):
        inactive.add("cleanup")
    need(all(prior.base.duration(row[k], measure and k not in inactive) for k in CLOCKS)
         and row["inner"] == row["setup"] + row["compute"] + row["cleanup"]
         and (not measure or max(row["startup"], row["read"] + row["inner"]) < row["launch"]),
         "clock relationship")


def validate(record, pin):
    py = record["py"]
    need(set(record) == {"py", "python", "macos", "machine", "lock", "blocks"}
         and py in BUILDS and record["lock"] == stamp(pin) and record["machine"] == "arm64"
         and re.fullmatch(r"3\." + py[1:] + r"\.[0-9]+", record["python"])
         and re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", record["macos"])
         and type(record["blocks"]) is list, "record identity")
    for job, runs in zip(pin["jobs"], record["blocks"], strict=True):
        need(type(runs) is list, "block")
        for method, row in zip(job["orders"][py], runs, strict=True):
            observation(job, method, row)
    return py


def verify(pin, paths):
    records = {}
    for path in paths:
        record = read(path)
        py = validate(record, pin)
        need(py not in records, "duplicate build")
        records[py] = record
    return records
