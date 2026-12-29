"""Archive-only verification of two-stage registrations, calls and selection."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
POOL = HERE.parent / "stages"
FORMAT = "dual-1"
SOURCE = "70aa5929bc249bfa563d7c1eae9251f1041c8550"
PIN = "fa0797460facc7f3527c9da10a6f0074825d9c5335877bdeb66916fe401536b9"
FILES = ("PLAN.md", "protocol.py", "driver.py", "execution.py", "probes.py", "tables.py",
         "check.py", "check_probes.py", "admission.py", "reviews.json")
SHARED = ("methods.py", "frozen/first.py")
CODES = tuple((chr(64+i//26) if i >= 26 else "") + chr(65+i%26) for i in range(99))
DEV = tuple(c for i, c in enumerate(CODES) if i//9 in (2, 6, 10))
CONFIRM = tuple(c for c in CODES if c not in DEV)
KINDS = ("int", "str", "bytes")
KIND = {c: KINDS[i % 3] for i, c in enumerate(CODES)}
PREPARED = {c: KINDS[(i // 3) % 3] for i, c in enumerate(CODES)}
SEEDS = {"dev": (186293741,), "confirm": (319749151, 470161211, 812845909)}
SIZES = (24, 384, 3072)
SHAPES = ("Unique", "Pairs", "Shared", "Dense")
FREQUENCY = dict(zip(SHAPES, (1, 2, 6, 24)))
CONTROLS = ("Direct", "Keys", "Map", "Author")
BUILDS = ("3.13", "3.15")
HASH_SEED = "804731"
LIMIT = 3_700_000
STATIC = ("syntax", "length", "definitions", "signature", "imports", "restricted", "load")
CASES = (
    "empty", "singleton", "short", "repeated", "projection", "distinct", "late-input",
    "late-projection", "alternating", "rollover", "colliding-input", "colliding-projection",
    "unicode", "bytes-text", "numeric", "mixed-projection", "ineligible-input",
    "ineligible-projection", "late-mixed", "int-subclass", "str-subclass", "bytes-subclass",
    "unhashable", "opaque-projection", "answers", "prepare-key", "finish-key",
    "prepare-error", "finish-error", "stop-prepare", "stop-finish", "late-stop-prepare",
    "late-stop-finish", "recovery",
)
REASONS = ("touched", "foreign", "continued", "raised", "error", "order", "extra",
            "container", "length", "type", "value")


FAILURES = ("raised", "changed", "wrong")


def need(test, reason):
    if not test:
        raise ValueError(reason)


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def mark(data):
    return digest(wire(data))


def read(path):
    with path.open("rb") as handle:
        raw = handle.read(LIMIT)
    need(len(raw) < LIMIT, "oversized file")
    obj = json.loads(raw)
    need(type(obj) is dict and set(obj) == {"record", "sha256"} and
         raw == wire(obj) + b"\n" and mark(obj["record"]) == obj["sha256"],
         "record checksum or encoding changed")
    return obj["record"]


def save(path, record):
    key = mark(record)
    raw = wire(dict(record=record, sha256=key)) + b"\n"
    need(len(raw) < LIMIT, "oversized record")
    with path.open("xb") as handle:
        handle.write(raw)
    print(path.name, key, len(raw), "bytes")


def pin(path):
    need(path.is_file() and not path.is_symlink(), "expected an ordinary file " + path.name)
    return digest(path.read_bytes())


def manifest(entries, rejected):
    need(entries.is_dir() and set(rejected) <= set(CODES) and
         all(re.fullmatch(r"[a-zA-Z0-9 _,()/.+-]{1,180}", reason) and reason.strip()
             for reason in rejected.values()), "invalid source directory or rejection")
    prior = POOL / "sources.json"
    need(pin(prior) == PIN, "changed two-stage source lock")
    archive = read(prior)
    shared = {name: pin(HERE / name) for name in SHARED}
    apps = {code: pin(POOL / "entries" / code / "application.py") for code in CODES}
    need(apps == archive["applications"] and
         all(entry["status"] == "ok" for entry in archive["entries"].values()) and
         shared["frozen/first.py"] == archive["package"]["speedups/first.py"], "changed application or control")
    candidates = {}
    for code in CODES:
        path = entries / code / "candidate.py"
        candidates[code] = pin(path) if path.is_file() else None
    reviews = json.loads((HERE / "reviews.json").read_bytes())
    need(set(reviews) == set(CODES), "review coverage")
    for i, code in enumerate(CODES):
        review = reviews[code]
        need(review["reviewer"] == CODES[(i-37) % len(CODES)] and
             review["source_sha256"] == candidates[code] and review["status"] == "pass" and
             not review["concern"] and all(review[k].strip() for k in ("order", "capacity", "idea")),
             "review source, assignment or disposition")
    return dict(format=FORMAT, prior=SOURCE, archive=PIN, applications=apps, controls=shared,
                files={name: pin(HERE / name) for name in FILES}, candidates=candidates,
                rejected=rejected)


def locked(entries):
    lock = read(HERE / "sources.json")
    need(wire(lock) == wire(manifest(entries, lock["rejected"])), "source drift")
    return lock


def version(runtime):
    tag = ".".join(runtime["python"].split(".")[:2])
    need(tag in BUILDS and re.fullmatch(r"3\.1[35]\.[0-9]+", runtime["python"]) and
         runtime == dict(python=runtime["python"], os="Darwin", machine="arm64", hash_seed=HASH_SEED),
         "requires regular arm64 Darwin CPython 3.13 or 3.15")
    return tag


def excluded(lock, code):
    if code in lock["rejected"]:
        return "excluded"
    if lock["candidates"][code] is None:
        return "missing"
    return None


def validate_probes(record, lock):
    need(set(record) == {"format", "source", "stage", "runtime", "slots"} and
         record["format"] == FORMAT and record["stage"] == "probes" and
         record["source"] == mark(lock) and set(record["slots"]) == set(CODES), "probe identity")
    for code, status in record["slots"].items():
        skip = excluded(lock, code)
        if skip:
            need(status == skip, "review or missing status")
        elif type(status) is str:
            need(status in ("ok", *STATIC), "probe outcome")
        else:
            need(type(status) is dict and bool(status) and set(status) <= set(CASES) and
                 all(reason in REASONS for reason in status.values()), "probe failures")
    return version(record["runtime"])


def qualified(probes, lock):
    need(tuple(validate_probes(r, lock) for r in probes) == BUILDS, "need both probe builds")
    return tuple(c for c in CODES if all(r["slots"][c] == "ok" for r in probes))


def records(stage):
    return [read(HERE / f"{stage}{tag}.json") for tag in ("313", "315")]


def stage(choice):
    return "dev" if choice is None else "confirm"


def header(lock, probes, choice):
    return dict(format=FORMAT, source=mark(lock), stage=stage(choice), probes=list(map(mark, probes)),
                selection=None if choice is None else mark(choice))


def requests(stage):
    for code in DEV if stage == "dev" else CONFIRM:
        for seed in SEEDS[stage]:
            for n in SIZES:
                for shape in SHAPES:
                    distinct = n // FREQUENCY[shape]
                    yield dict(app=code, seed=seed, size=n, shape=shape, unique=distinct)


def validate_panel(panel, lock, probes, choice):
    allowed = qualified(probes, lock)
    if choice is not None:
        need(set(choice["picks"]) <= set(allowed) and choice["picks"], "invalid choices")
    need({k: v for k, v in panel.items() if k != "jobs"} == header(lock, probes, choice),
         "registration origin")
    seen = set()
    for job, expected in zip(panel["jobs"], requests(stage(choice)), strict=True):
        identity = (job["app"], job["input"])
        need(wire(job) == wire(dict(expected, input=job["input"], prepared=job["prepared"],
                                    answer=job["answer"])) and
             all(re.fullmatch("[0-9a-f]{64}", job[k]) for k in ("input", "prepared", "answer")) and
             identity not in seen, "job description, fingerprint or repeat")
        seen.add(identity)


def registered(lock, probes, choice):
    panel = read(HERE / (stage(choice) + "jobs.json"))
    validate_panel(panel, lock, probes, choice)
    return panel


def order(job, codes, build):
    prefix = FORMAT + "/order/{app}/{seed}/{size}/{shape}/".format(**job)
    return sorted((*CONTROLS, *codes), key=lambda name: digest((prefix + name).encode()),
                  reverse=build == BUILDS[1])


def success(value):
    return type(value) is int and 0 < value < 2**63


def failure(value):
    return value[1] if type(value) is list else value


def validate(record, lock, probes, choice, panel):
    head = dict(header(lock, probes, choice), panel=mark(panel))
    need({k: v for k, v in record.items() if k not in ("runtime", "results")} == head, "call origin")
    index = BUILDS.index(version(record["runtime"]))
    need(record["runtime"] == probes[index]["runtime"], "different probe and measurement build")
    codes = qualified(probes, lock) if choice is None else choice["picks"]
    for row, job in zip(record["results"], panel["jobs"], strict=True):
        names = order(job, codes, BUILDS[index])
        need(set(row) == {"input", "answer", "order", "ns"} and
             row["input"] == job["input"] and row["answer"] == job["answer"] and
             row["order"] == names and type(row["ns"]) is list and len(row["ns"]) == len(names),
             "job fingerprint, order or length")
        for value in row["ns"]:
            need(success(value) or value == "import" or
                 type(value) is list and len(value) == 2 and success(value[0]) and value[1] in FAILURES,
                 "duration or failure")
    return BUILDS[index]


def pair(data, lock, probes, choice, panel):
    validate_panel(panel, lock, probes, choice)
    need(tuple(validate(r, lock, probes, choice, panel) for r in data) == BUILDS,
         "expected 3.13 followed by 3.15")
    candidates = qualified(probes, lock) if choice is None else choice["picks"]
    failures, rows, invalid = [], [], set()
    for i, job in enumerate(panel["jobs"]):
        times = []
        for tag, record in zip(BUILDS, data):
            row = record["results"][i]
            methods = dict(zip(row["order"], row["ns"]))
            for name, value in methods.items():
                if not success(value):
                    failures.append((i, tag, name, failure(value)))
                    invalid.add(name)
            times.append(methods)
        rows.append((i, job, times))
    return rows, [code for code in candidates if code not in invalid], failures


def choose(data, lock, probes, panel):
    rows, eligible, _ = pair(data, lock, probes, None, panel)
    totals = {code: sum(t[code] for _, _, pair in rows for t in pair) for code in eligible}
    ranked = sorted(eligible, key=lambda c: (totals[c], CODES.index(c)))
    return dict(header(lock, probes, None), development=list(map(mark, data)),
                totals=totals, ranking=ranked, picks=ranked[:5])


def selected(lock, probes):
    choice = read(HERE / "selection.json")
    need(wire(choice) == wire(choose(records("dev"), lock, probes, registered(lock, probes, None))),
         "development recordings or selection changed")
    return choice
