"""Locked inputs, reporting pairs and archive-only validation for the bundled map."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SUITE = HERE.parent / "first-maps"
FORMAT = "first-bundled-1"
APPLICATIONS = "74b4da8eb803cf6ccd43919784c580735fcefd12"
REGISTRY = "082c4069414b1637de30e7c78a109415e44eb908a95c5df7405e77629141f42d"
REGISTRATION = "8f1c9e796a2d7eafd5561e75adc988e0a12905e980640ee2074c0193d120bfda"
REVISION = "5343073ba3b993817796d9cdc3b8dc14bacf8585"
PACKAGE = "a0e6acd1fe837075e209eef9be4701b2c7710eea5f947fe3da9cfd7e6278b69b"
FILES = ("PLAN.md", "driver.py", "protocol.py", "study.py", "wheels.py", "tables.py", "check.py")
SEEDS = (12963143, 264841037, 475693231, 703151323, 882341609)
SIZES = (8, 256, 6144)
SHAPES = ("Repeat", "Unique", "Change", "Reverse")
BUILDS = ("3.13", "3.15")
HASH_SEED = "473933"
METHODS = ("Direct", "Keys", "Author", "Portable", "Bundled")
CODES = tuple((chr(64+i//26) if i >= 26 else "")+chr(65+i%26) for i in range(99))
KINDS = ("int", "str", "bytes")
KIND = {c: KINDS[i % 3] for i, c in enumerate(CODES)}
FAILURES = ("import", "raised", "changed", "wrong")
MAX_BYTES = 3_700_000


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
    print(path.name, digest(raw), len(raw), "bytes")


def read(path):
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES)
    need(len(raw) < MAX_BYTES, "oversized record")
    data = json.loads(raw)
    need(type(data) is dict and set(data) == {"record", "sha256"} and
         type(data["record"]) is dict and stamp(data["record"]) == data["sha256"] and
         raw == wire(data) + b"\n", "checksum or canonical JSON mismatch")
    return data["record"]


def suite():
    path = SUITE / "sources.json"
    need(digest(path.read_bytes()) == REGISTRY, "changed first-maps registry")
    registered = read(path)
    hashes = registered["applications"]
    need(not registered["rejected"] and set(hashes) == set(CODES), "unexpected exclusions")
    controls = registered["files"]["methods.py"]
    need(digest((SUITE / "methods.py").read_bytes()) == controls, "changed Direct or Keys")
    for code in CODES:
        path = SUITE / "entries" / code / "application.py"
        need(digest(path.read_bytes()) == hashes[code], f"changed application {code}")
    return dict(revision=APPLICATIONS, registry=REGISTRY, controls=controls, applications=hashes)


def jobs():
    for seed in SEEDS:
        for size in SIZES:
            for shape in SHAPES:
                unique = (max(1, size//16) if shape == "Repeat" else size if shape == "Unique"
                          else size//2 + max(1, size//32))
                yield dict(seed=seed, size=size, shape=shape, unique=unique)


JOBS = tuple(jobs())


def order(code, job, build):
    """Balance all five positions. Reverse the order on the second build."""
    prefix = f"{FORMAT}/order/{code}/{job['size']}/{job['shape']}/"
    arms = sorted(METHODS, key=lambda name: digest((prefix + name).encode("ascii")))
    offset = SEEDS.index(job["seed"])
    result = [arms[(j+offset) % 5] for j in (0, 1, 4, 2, 3)]
    return result if build == BUILDS[0] else result[::-1]


def validate_registration(entries):
    need(type(entries) is dict and set(entries) == set(CODES), "missing application")
    for code, entry in entries.items():
        if entry.get("status") == "failed":
            need(set(entry) == {"status", "stage"} and entry["stage"] in
                 ("import", "descriptor", "generate", "convert", "layout"), "failure stage")
            continue
        need(set(entry) == {"status", "label", "output", "jobs"} and entry["status"] == "ok" and
             re.fullmatch(r"[\x20-\x7e]{1,60}", entry["label"]) and "|" not in entry["label"] and
             entry["output"] in KINDS and type(entry["jobs"]) is list, "entry shape")
        seen = set()
        for job, row in zip(JOBS, entry["jobs"], strict=True):
            need(set(row) == {*job, "input", "answer"} and checksum(row["input"]) and
                 checksum(row["answer"]) and row["input"] not in seen and
                 wire(row) == wire(dict(job, input=row["input"], answer=row["answer"])),
                 f"bad input registration for {code}")
            seen.add(row["input"])


def manifest(package, entries):
    need(stamp(package) == PACKAGE, "different package sources")
    validate_registration(entries)
    need(stamp(entries) == REGISTRATION, "registration changed")
    return dict(format=FORMAT, revision=REVISION, suite=suite(), package=package,
                files={name: digest((HERE / name).read_bytes()) for name in FILES},
                entries=entries)


def locked():
    pin = read(HERE / "sources.json")
    need(wire(pin) == wire(manifest(pin["package"], pin["entries"])), "changed source lock")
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
    wheel = record["wheel"]
    suffix = f"cp{tag.replace('.', '')}"
    pattern = r"speedups_lab-[0-9]+\.[0-9]+\.[0-9]+-" + suffix + "-" + suffix + r"-macosx_11_0_arm64\.whl"
    need(set(wheel) == {"filename", "sha256", "extension", "package"} and
         re.fullmatch(pattern, wheel["filename"]) and checksum(wheel["sha256"]) and
         checksum(wheel["extension"]) and wheel["package"] == PACKAGE, "artifact identity")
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
                need(set(row) == {"input", "answer", "order", "ns"} and
                     row["input"] == job["input"] and row["answer"] == job["answer"] and
                     row["order"] == order(code, job, tag) and
                     type(row["ns"]) is list and len(row["ns"]) == len(METHODS) and
                     all((type(n) is int and 0 < n < 2**63) or n in FAILURES for n in row["ns"]),
                     f"order, identity or observation for {code}")
    return tag


def pair(records, pin):
    need(tuple(validate(r, pin) for r in records) == BUILDS, "provide 3.13 followed by 3.15")
    kept, failed = [], {}
    for code in CODES:
        problems = []
        reg = pin["entries"][code]
        if reg["status"] != "ok":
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
