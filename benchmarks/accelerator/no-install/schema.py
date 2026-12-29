"""Lock this study and reuse just the pinned catalogue and record codec."""
from hashlib import sha256
from pathlib import Path
import re
from types import ModuleType

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRIOR = HERE.parent / "new-install"
FORMAT = "no-install-1"
FILES = ("PLAN.md", "check.py", "driver.py", "schema.py", "tables.py", "worker.py")
SCRIPTS = {
    "drop-in/speedups_first.py": "ebcac1b1d2274bd11a6b1be4e7e809292860903e333aecdecbd3ebd527f0f1f5",
    "first_from_wheel.py": "c3d7de644fda3ac38bb37a59e5ef760026d3e738e180bcd66114f5da94cc972f",
    "native_from_wheel.py": "c46ea7dad5b985dc9d9c44449faef2906be1fb097db36e9e9e8c55473823f060",
}
CATALOGUE = {
    "protocol.py": "76cdc3535ae05e16cdb6cd677c627871f868318843ae7369e434c7441fbf1b00",
    "sources.json": "2cd2beda815b02c6af5552f12c922a0f1f8ca47cae5071b6bd2fdc98403d6f53",
}
PURE = dict(filename="speedups_lab-0.21.0-py3-none-any.whl",
            sha256="ef7c85a3d6c196252608e3f56304a1bd568a17a106605e06528bdb75ad72550e")
MODULES = {"Direct": [], "Keys": [], "File": ["speedups_first"],
           "Zip": ["first_from_wheel", "speedups", "speedups.first"],
           "Native": ["native_from_wheel"]}
METHODS = tuple(MODULES)
CLOCKS = ("startup", "read", "setup", "compute", "cleanup", "inner", "launch")


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("source or wheel mismatch for " + path.name)
    return raw


# Use the verified bytes even if a previous local import left a bytecode cache.
base = ModuleType("_catalogue")
base.__file__ = str(PRIOR / "protocol.py")
exec(compile(checked(Path(base.__file__), CATALOGUE["protocol.py"]), base.__file__, "exec"),
     vars(base))
need, wire, stamp, read, write = base.need, base.wire, base.stamp, base.read, base.write
BUILDS, CASES = base.BUILDS, base.CASES


def schedule(jobs):
    registered = {(j["seed"], j["n"], j["shape"]): j for j in jobs}
    for i, seed in enumerate(base.SEEDS):
        for n, shape in sorted(CASES, key=lambda case: stamp((FORMAT, "job", seed, case))):
            arms = sorted(METHODS, key=lambda m: stamp((FORMAT, "arm", n, shape, m)))
            order = [arms[(i+j) % 5] for j in (0, 1, 4, 2, 3)]
            yield dict(registered[seed, n, shape], orders={"313": order, "315": order[::-1]})


def manifest():
    for name, expected in CATALOGUE.items():
        checked(PRIOR / name, expected)
    for name, expected in SCRIPTS.items():
        checked(ROOT / "examples" / name, expected)
    prior = read(PRIOR / "sources.json")
    return dict(format=FORMAT, revision=prior["revision"], catalogue=CATALOGUE, scripts=SCRIPTS,
                files={name: base.digest((HERE / name).read_bytes()) for name in FILES},
                jobs=list(schedule(prior["jobs"])), wheels=dict(prior["wheels"], pure=PURE))


def materialize(pin, folder=None):
    for i, job in enumerate(pin["jobs"]):
        raw, answer = base.material(job)
        need(base.digest(raw) == job["input"] and answer == job["answer"], "catalogue drift")
        if folder:
            (folder / f"input-{i}").write_bytes(raw)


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
    if method != "Native":
        inactive.add("cleanup")
    need(all(base.duration(row[k], measure and k not in inactive) for k in CLOCKS)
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
