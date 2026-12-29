"""Generate the catalogue, freeze portable evidence and validate the two nested clocks."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PLAN = "df3941d140f6417174d180bc38883fc8e107ca5c729adc0b8a0789f9bceaff52"
FORMAT = "new-install-1"
FILES = ("PLAN.md", "check.py", "driver.py", "protocol.py", "tables.py", "wheels.py", "worker.py")
SEEDS = (16934147, 242908577, 379147891, 659172481, 926351761)
CASES = tuple((n, k) for n in (256, 131072) for k in ("Unique", "Shared"))
BUILDS = ("313", "315")
METHODS = ("Bare", "Direct", "Keys", "Portable", "Bundled")
HASH_SEED = "821731"
SETUP = ("venv", "bootstrap", "install")
CLOCKS = ("read", "imports", "compute", "inner", "startup", "launch")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def wire(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, allow_nan=False).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def stamp(x):
    return digest(wire(x))


def write(path, data):
    raw = wire(dict(data=data, sha256=stamp(data))) + b"\n"
    need(len(raw) < 3_800_000, "record too large")
    with path.open("xb") as f:
        f.write(raw)
    print("SHA-256", digest(raw), len(raw), "bytes")


def read(path):
    with path.open("rb") as f:
        raw = f.read(3_800_000)
    need(len(raw) < 3_800_000, "record too large")
    data = json.loads(raw)["data"]
    need(wire(dict(data=data, sha256=stamp(data))) + b"\n" == raw, "record changed")
    return data


def schedule():
    for pos, seed in enumerate(SEEDS):
        for n, shape in sorted(CASES, key=lambda case: stamp((FORMAT, "job", seed, case))):
            arms = sorted(METHODS, key=lambda m: stamp((FORMAT, "arm", n, shape, m)))
            order = [arms[(pos+j) % 5] for j in (0, 1, 4, 2, 3)]
            yield dict(n=n, shape=shape, seed=seed, k=n if shape == "Unique" else min(128, n//16),
                       orders={"313": order, "315": order[::-1]})


def material(job):
    n, seed, k = job["n"], job["seed"], job["k"]
    ids = list(range(n))
    state = int(stamp((FORMAT, "lines", seed, n, k))[:8], 16)
    for j in range(n-1, 0, -1):
        state = (1664525 * state + 1013904223) & 0xffffffff
        i = state * (j+1) >> 32
        ids[i], ids[j] = ids[j], ids[i]
    raw = "".join(f"  ＣＡＦＥ\u0301   Ｓｈｅｌｆ  {seed}-{i % k}   \tR{seed}-{i}\n"
                  for i in ids).encode("utf8")
    # Independent of the worker's split, normalization and casefold code.
    answer = tuple(f"café shelf {seed}-{i % k}" for i in ids)
    return raw, digest(repr(answer).encode("utf8"))


def register(root=None):
    jobs = []
    for i, spec in enumerate(schedule()):
        raw, answer = material(spec)
        if root:
            (root / f"input-{i}").write_bytes(raw)
        jobs.append(dict(spec, input=digest(raw), answer=answer))
    need(len({job["input"] for job in jobs}) == 20, "duplicate input")
    return jobs


def manifest(revision, package, wheels, jobs):
    files = {name: digest((HERE / name).read_bytes()) for name in FILES}
    need(files["PLAN.md"] == PLAN and re.fullmatch("[0-9a-f]{40}", revision), "plan or revision")
    need({"speedups/__init__.py", "speedups/first.py", "speedups/fused.c"} <= set(package)
         and all(re.fullmatch(r"speedups/\w+\.(py|c)", k) and re.fullmatch("[0-9a-f]{64}", v)
                 for k, v in package.items()), "source inventory")
    need(set(wheels) == set(BUILDS), "two wheels required")
    for py, wheel in wheels.items():
        need(set(wheel) == {"filename", "sha256", "version", "extension", "extension_sha256"}
             and wheel["version"] == "0.21.0"
             and wheel["filename"] == f"speedups_lab-0.21.0-cp{py}-cp{py}-macosx_11_0_arm64.whl"
             and wheel["extension"] == f"speedups/_fused.cpython-{py}-darwin.so"
             and all(re.fullmatch("[0-9a-f]{64}", wheel[k]) for k in ("sha256", "extension_sha256")),
             "wheel registration")
    for spec, job in zip(schedule(), jobs, strict=True):
        need(set(job) == {*spec, "input", "answer"} and wire({k: job[k] for k in spec}) == wire(spec)
             and all(re.fullmatch("[0-9a-f]{64}", job[k]) for k in ("input", "answer")), "job")
    return dict(format=FORMAT, revision=revision, files=files, package=package, wheels=wheels,
                jobs=jobs, hash_seed=HASH_SEED)


def locked(*, regenerate=False):
    pin = read(HERE / "sources.json")
    jobs = register() if regenerate else pin["jobs"]
    need(wire(pin) == wire(manifest(pin["revision"], pin["package"], pin["wheels"], jobs)),
         "source or catalogue drift")
    return pin


def duration(value, active):
    return type(value) is int and (0 < value < 2**63 if active else value == 0)


def observation(job, method, row, *, measure=True):
    need(set(row) == {*CLOCKS, "method", "modules", "input", "answer", "n"} and
         row["method"] == method and type(row["n"]) is int and row["n"] == job["n"]
         and row["input"] == job["input"] and row["answer"] == job["answer"], "worker identity")
    api = method in ("Portable", "Bundled")
    modules = row["modules"]
    need(type(modules) is list and modules == sorted(set(modules))
         and all(re.fullmatch(r"speedups(?:\.\w+)*", name) for name in modules)
         and ({"speedups", "speedups.first"} <= set(modules) if api else not modules)
         and ("speedups._fused" in modules) == (method == "Bundled"), "package import state")
    need(all(duration(row[k], measure and (k != "imports" or api)) for k in CLOCKS)
         and row["imports"] + row["compute"] == row["inner"]
         and (not measure or max(row["startup"], row["read"]+row["inner"]) < row["launch"]),
         "clock relationship")


def check_arm(job, method, run, *, measure=True):
    need(set(run) == {*SETUP, "pip", "method", "first", "second"} and run["method"] == method,
         "arm order or fields")
    installed = method != "Bare"
    need(all(duration(run[k], measure and (k == "venv" or installed)) for k in SETUP)
         and (re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}", run["pip"]) if installed else run["pip"] is None),
         "setup observations")
    for phase in ("first", "second"):
        observation(job, method, run[phase], measure=measure)
    need(run["first"]["modules"] == run["second"]["modules"], "module drift")


def validate(record, pin):
    py = record["py"]
    need(set(record) == {"py", "python", "macos", "machine", "wheel", "lock", "blocks"}
         and py in BUILDS and record["lock"] == stamp(pin) and record["wheel"] == pin["wheels"][py]
         and record["machine"] == "arm64" and re.fullmatch(r"3\." + py[1:] + r"\.[0-9]+", record["python"])
         and re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", record["macos"]), "record identity")
    versions = set()
    allowed = {"speedups", "speedups._fused"} | {
        name[:-3].replace("/", ".") for name in pin["package"] if name.endswith(".py")}
    for i, (job, block) in enumerate(zip(pin["jobs"], record["blocks"], strict=True)):
        need(set(block) == {"job", "runs"} and type(block["job"]) is int and block["job"] == i
             and type(block["runs"]) is list, "block")
        for method, run in zip(job["orders"][py], block["runs"], strict=True):
            check_arm(job, method, run)
            need(set(run["first"]["modules"]) <= allowed, "unknown package module")
            if run["pip"]:
                versions.add(run["pip"])
    need(len(versions) == 1, "pip version drift")
    return py


def verify(pin, paths):
    records = {}
    for path in paths:
        record = read(path)
        py = validate(record, pin)
        need(py not in records, "duplicate build")
        records[py] = record
    return records
