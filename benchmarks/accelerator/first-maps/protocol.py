"""Canonical files, application registration and shape of the first-call records."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
FORMAT = "first-maps-1"
SOURCE = "56871298ce456e170d211f638d7f6afc372f2138"
MODULE = "170bcc8245d1fafb16d121a8f2d66fef6d3b4a1cc539def9b4e6ce118aecf9b6"
FILES = ("PLAN.md", "protocol.py", "methods.py", "study.py", "driver.py", "tables.py",
         "check.py", "frozen/first.py")
CODES = tuple((chr(64+i//26) if i >= 26 else "")+chr(65+i%26) for i in range(99))
KINDS = ("int", "str", "bytes")
KIND = {c: KINDS[i % 3] for i, c in enumerate(CODES)}
BANDS = ("simple", "moderate", "expensive")
BAND = {c: BANDS[i//3 % 3] for i, c in enumerate(CODES)}
SEEDS = (39835147, 171039173, 528142697, 931804321)
SIZES = (16, 256, 6144)
SHAPES = ("Repeat", "Unique", "Change", "Reverse")
METHODS = ("Direct", "Keys", "Map", "Author")
BUILDS = ("3.13", "3.15")
LIMIT = 3_700_000
HASH_SEED = "280173"
STEPS = ("import", "descriptor", "visible", "generate", "convert", "duplicate")
FAILURES = ("import", "raised", "changed", "wrong")


def need(value, message):
    if not value:
        raise ValueError(message)


def wire(data):
    return json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def mark(data):
    return digest(wire(data))


def fingerprint(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None


def save(path, record):
    key = mark(record)
    raw = wire(dict(record=record, sha256=key)) + b"\n"
    need(len(raw) < LIMIT, "record too large")
    with path.open("xb") as f:
        f.write(raw)
    print(path.name, key, len(raw), "bytes")


def read(path):
    with path.open("rb") as f:
        raw = f.read(LIMIT)
    need(len(raw) < LIMIT, "oversized file")
    data = json.loads(raw)
    need(type(data) is dict and set(data) == {"record", "sha256"} and
         mark(data["record"]) == data["sha256"] and raw == wire(data)+b"\n",
         "noncanonical record or checksum mismatch")
    return data["record"]


def manifest(entries, rejected):
    need(entries.is_dir() and set(rejected) <= set(CODES) and
         all(re.fullmatch(r"[a-zA-Z0-9 ,_()/.+-]{1,180}", description)
             for description in rejected.values()), "expected entry root and valid rejection reasons")
    files = {name: digest((HERE/name).read_bytes()) for name in FILES}
    need(files["frozen/first.py"] == MODULE, "changed map_once")
    apps = {}
    for code in CODES:
        file = entries / code / "application.py"
        apps[code] = digest(file.read_bytes()) if file.is_file() else None
    need(any(apps.values()), "no applications")
    return dict(format=FORMAT, revision=SOURCE, files=files, applications=apps, rejected=rejected)


def locked(entries):
    lock = read(HERE / "sources.json")
    need(wire(lock) == wire(manifest(entries, lock["rejected"])), "changed sources")
    return lock


def excluded(lock, code):
    if code in lock["rejected"]:
        return "excluded"
    if lock["applications"][code] is None:
        return "missing"
    return None


def description(text):
    return type(text) is str and re.fullmatch(r"[\x20-\x7e]{1,60}", text) and "|" not in text


def jobs():
    for seed in SEEDS:
        for size in SIZES:
            for shape in SHAPES:
                unique = dict(Repeat=size//16, Unique=size, Change=size//2 + max(1, size//32),
                              Reverse=size//2 + max(1, size//32))[shape]
                yield dict(seed=seed, size=size, shape=shape, unique=unique)


JOBS = tuple(jobs())


def order(code, job, build):
    text = "first-maps-1/order/" + code + "/{size}/{shape}".format(**job)
    offset = int(digest(text.encode()), 16) + SEEDS.index(job["seed"])
    result = [METHODS[(i + offset) % 4] for i in (0, 1, 3, 2)]
    return result if build == "3.13" else result[::-1]


def validate_admission(data, lock):
    need(set(data) == {"format", "source", "entries"} and data["format"] == FORMAT and
         data["source"] == mark(lock) and set(data["entries"]) == set(CODES), "admission identity")
    for code, entry in data["entries"].items():
        skip = excluded(lock, code)
        if skip:
            need(entry == {"status": skip}, "review exclusion")
        elif entry.get("status") == "failed":
            need(set(entry) == {"status", "step", "seed"} and entry["step"] in STEPS and
                 (entry["seed"] is None or type(entry["seed"]) is int and entry["seed"] in SEEDS),
                 "admission failure")
        else:
            need(set(entry) == {"status", "label", "output", "pools", "jobs"} and
                 entry["status"] == "ok" and description(entry["label"]) and
                 entry["output"] in KINDS and type(entry["pools"]) is list and len(entry["pools"]) == 4 and
                 all(type(pair) is list and len(pair) == 2 and all(map(fingerprint, pair))
                     for pair in entry["pools"]) and len({pair[0] for pair in entry["pools"]}) > 1,
                 "application description")
            seen = set()
            for row, schedule in zip(entry["jobs"], JOBS, strict=True):
                need(set(row) == {"input", "answer", *schedule} and
                     all(fingerprint(row[key]) for key in ("input", "answer")) and
                     wire(row) == wire(dict(schedule, input=row["input"], answer=row["answer"])) and
                     row["input"] not in seen, "duplicate or unregistered job")
                seen.add(row["input"])


def admitted(lock):
    record = read(HERE / "admission.json")
    validate_admission(record, lock)
    return record


def version(runtime):
    tag = ".".join(runtime["python"].split(".")[:2])
    need(tag in BUILDS and re.fullmatch(r"3\.1[35]\.[0-9]+", runtime["python"]) and
         runtime == dict(python=runtime["python"], os="Darwin", machine="arm64", hash_seed=HASH_SEED),
         "runtime")
    return tag


def validate(record, data):
    need(set(record) == {"format", "admission", "runtime", "entries"} and
         record["format"] == FORMAT and record["admission"] == mark(data) and
         set(record["entries"]) == set(CODES), "record origin")
    tag = version(record["runtime"])
    for code, entry in record["entries"].items():
        accepted = data["entries"][code]["status"] == "ok"
        if entry["status"] == "drift":
            need(entry == {"status": "drift"}, "unexpected drift details")
        elif not accepted:
            need(entry == {"status": "skipped"}, "timed an excluded entry")
        else:
            need(set(entry) == {"status", "rows"} and entry["status"] == "checked", "timed entry")
            for obs, job in zip(entry["rows"], data["entries"][code]["jobs"], strict=True):
                need(set(obs) == {"input", "answer", "order", "ns"} and
                     obs["input"] == job["input"] and obs["answer"] == job["answer"] and
                     obs["order"] == order(code, job, tag) and type(obs["ns"]) is list and
                     len(obs["ns"]) == 4 and all((type(ns) is int and 0 < ns < 2**63) or ns in FAILURES
                                                  for ns in obs["ns"]), "call order or duration")
    return tag


def problems(code, records, data, lock):
    reasons = []
    prior = data["entries"][code]
    if prior["status"] != "ok":
        stage = prior["status"]
        if stage == "failed":
            stage += " during " + prior["step"]
        if stage == "excluded":
            stage += " " + lock["rejected"][code]
        reasons.append(stage)
    for tag, r in zip(BUILDS, records):
        entry = r["entries"][code]
        if entry["status"] == "drift":
            reasons.append(tag + " registration drift")
        for i, row in enumerate(entry.get("rows", ())):
            for name, value in zip(row["order"], row["ns"]):
                if type(value) is str:
                    reasons.append(f"{tag} job {i} {name} {value}")
    return reasons


def pair(records, data, lock):
    need(tuple(validate(record, data) for record in records) == BUILDS,
         "provide 3.13 followed by 3.15")
    kept, failed = [], {}
    for code in CODES:
        reasons = problems(code, records, data, lock)
        if reasons:
            failed[code] = reasons
        else:
            kept.append(code)
    return kept, failed
