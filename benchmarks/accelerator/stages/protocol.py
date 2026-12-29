"""Design and offline evidence checks for first-use two-stage jobs."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
FORMAT = "stages-1"
PLAN = "238db56846439dffcffcefb0b5b6a8745f53cf8e670646c5137124c197f3457b"
FILES = ("PLAN.md", "check.py", "controls.py", "driver.py", "protocol.py", "study.py",
         "tables.py", "wheels.py")
SEEDS = (46918471, 213685903, 412572881, 679130219, 974836951)
SIZES = (16, 256, 4096)
SHAPES = ("Unique", "Collapsed")
BUILDS = ("3.13", "3.15")
HASH_SEED = "604129"
METHODS = ("Direct", "Keys", "Author", "Portable", "Bundled")
CODES = tuple((chr(64+i//26) if i >= 26 else "")+chr(65+i%26) for i in range(99))
KINDS = ("int", "str", "bytes")
RAW = {code: KINDS[i % 3] for i, code in enumerate(CODES)}
PREPARED = {code: KINDS[(i//3) % 3] for i, code in enumerate(CODES)}
JOBS = tuple(dict(seed=s, n=n, shape=shape, k=n if shape == "Unique" else n//16)
             for s in SEEDS for n in SIZES for shape in SHAPES)
IDENTITY = ("input", "prepared", "answer")
FAILURES = ("import", "raised", "changed", "wrong")
MAX_BYTES = 3_850_000


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode("ascii")


def stamp(value):
    return digest(wire(value))


def checksum(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None


def write(path, record):
    raw = wire(dict(record=record, sha256=stamp(record))) + b"\n"
    need(len(raw) < MAX_BYTES, "record too large")
    with path.open("xb") as handle:
        handle.write(raw)
    print("SHA-256", digest(raw), len(raw), "bytes")


def read(path):
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES)
    need(len(raw) < MAX_BYTES, "oversized record")
    data = json.loads(raw)
    need(type(data) is dict and set(data) == {"record", "sha256"} and
         type(data["record"]) is dict and stamp(data["record"]) == data["sha256"] and
         raw == wire(data) + b"\n", "checksum or canonical JSON mismatch")
    return data["record"]


def application(code):
    return HERE / "entries" / code / "application.py"


def suite():
    files = {}
    for code in CODES:
        path = application(code)
        files[code] = digest(path.read_bytes()) if path.is_file() else None
    return files


def order(code, job, build):
    prefix = f"{FORMAT}/order/{code}/{job['n']}/{job['shape']}/"
    arms = sorted(METHODS, key=lambda name: digest((prefix + name).encode("ascii")))
    offset = SEEDS.index(job["seed"])
    result = [arms[(j+offset) % 5] for j in (0, 1, 4, 2, 3)]
    return result if build == BUILDS[0] else result[::-1]


def validate_registration(entries, applications):
    need(type(entries) is dict and set(entries) == set(applications) == set(CODES), "slot coverage")
    for code, entry in entries.items():
        if applications[code] is None:
            need(entry == {"status": "missing"}, "unregistered slot")
            continue
        need(checksum(applications[code]), "application digest")
        if entry.get("status") == "failed":
            need(set(entry) == {"status", "stage"} and entry["stage"] in
                 ("import", "descriptor", "generate", "prepare", "finish", "layout"),
                 "failure stage")
            continue
        need(set(entry) == {"status", "label", "output", "jobs"} and entry["status"] == "ok" and
             re.fullmatch(r"[\x20-\x7e]{1,60}", entry["label"]) and "|" not in entry["label"] and
             entry["output"] in KINDS and type(entry["jobs"]) is list, "entry shape")
        seen = set()
        for job, row in zip(JOBS, entry["jobs"], strict=True):
            need(set(row) == {*job, *IDENTITY} and all(checksum(row[k]) for k in IDENTITY)
                 and row["input"] not in seen and wire({k: row[k] for k in job}) == wire(job),
                 "changed input registration for " + code)
            seen.add(row["input"])


def validate_sources(revision, package, wheels):
    need(re.fullmatch("[0-9a-f]{40}", revision) and
         {"speedups/__init__.py", "speedups/first.py", "speedups/fused.c"} <= set(package)
         and all(re.fullmatch(r"speedups/\w+\.(py|c)", k) and checksum(v)
                 for k, v in package.items()), "package source inventory")
    need(set(wheels) == set(BUILDS), "two native wheels required")
    for tag, wheel in wheels.items():
        py = tag.replace(".", "")
        version = wheel["version"]
        need(set(wheel) == {"filename", "version", "extension", "sha256", "extension_sha256"}
             and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)
             and wheel["filename"] == f"speedups_lab-{version}-cp{py}-cp{py}-macosx_11_0_arm64.whl"
             and wheel["extension"] == f"speedups/_fused.cpython-{py}-darwin.so"
             and checksum(wheel["sha256"]) and checksum(wheel["extension_sha256"]),
             "wheel identity")


def manifest(revision, package, wheels, entries):
    files = {name: digest((HERE / name).read_bytes()) for name in FILES}
    need(files["PLAN.md"] == PLAN, "plan differs")
    validate_sources(revision, package, wheels)
    applications = suite()
    validate_registration(entries, applications)
    return dict(format=FORMAT, revision=revision, files=files, applications=applications,
                package=package, wheels=wheels, hash_seed=HASH_SEED, entries=entries,
                types={code: [RAW[code], PREPARED[code]] for code in CODES})


def locked():
    pin = read(HERE / "sources.json")
    rebuilt = manifest(pin["revision"], pin["package"], pin["wheels"], pin["entries"])
    need(wire(pin) == wire(rebuilt), "changed source lock")
    return pin


def version(runtime):
    need(set(runtime) == {"python", "os", "machine", "hash_seed"} and
         re.fullmatch(r"3\.1[35]\.[0-9]+", runtime["python"]) and
         runtime["os"] == "Darwin" and runtime["machine"] == "arm64" and
         runtime["hash_seed"] == HASH_SEED, "unexpected runtime")
    return runtime["python"].rsplit(".", 1)[0]


def validate(record, pin):
    need(set(record) == {"format", "source", "runtime", "wheel", "entries"} and
         record["format"] == FORMAT and record["source"] == stamp(pin) and
         set(record["entries"]) == set(CODES), "record identity")
    tag = version(record["runtime"])
    need(record["wheel"] == pin["wheels"][tag], "wrong wheel")
    for code, entry in record["entries"].items():
        admitted = pin["entries"][code]
        if admitted["status"] != "ok":
            need(entry == {"status": "skipped"}, "call on unregistered entry")
        elif entry.get("status") == "drift":
            need(entry == {"status": "drift"}, "unexpected drift details")
        else:
            need(set(entry) == {"status", "rows"} and entry["status"] == "checked" and
                 type(entry["rows"]) is list, "entry status")
            for row, job in zip(entry["rows"], admitted["jobs"], strict=True):
                need(set(row) == {*IDENTITY, "order", "ns"} and
                     all(row[k] == job[k] for k in IDENTITY) and
                     row["order"] == order(code, job, tag) and
                     type(row["ns"]) is list and len(row["ns"]) == len(METHODS) and
                     all((type(n) is int and 0 < n < 2**63) or n in FAILURES for n in row["ns"]),
                     "order, identity or observation for " + code)
    return tag


def pair(records, pin):
    need(tuple(validate(r, pin) for r in records) == BUILDS, "provide 3.13 followed by 3.15")
    kept, failed = [], {}
    for code in CODES:
        problems = []
        reg = pin["entries"][code]
        if reg["status"] == "missing":
            problems.append("missing submission")
        elif reg["status"] == "failed":
            problems.append("registration " + reg["stage"])
        for tag, record in zip(BUILDS, records):
            entry = record["entries"][code]
            if entry["status"] == "drift":
                problems.append(tag + " registration drift")
            for i, row in enumerate(entry.get("rows", ())):
                for method, value in zip(row["order"], row["ns"]):
                    if type(value) is str:
                        problems.append(f"{tag} job {i} {method} {value}")
        if problems:
            failed[code] = problems
        else:
            kept.append(code)
    return kept, failed
