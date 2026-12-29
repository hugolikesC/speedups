"""Offline verification for the total-function challenge. Never import submissions here."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
POOL = HERE.parent / "stages"
FORMAT = "total-1"
PLAN = "3dfbb8ad01151b82223f6b5b9171ac556365c2f42fd570ff2143c69b6049babb"
PRIOR = "fa0797460facc7f3527c9da10a6f0074825d9c5335877bdeb66916fe401536b9"
FILES = ("PLAN.md", "protocol.py", "driver.py", "execution.py", "probes.py", "tables.py",
         "methods.py", "frozen/first.py", "check.py")
SUBMISSION = ("candidate.py", "check.py", "README.md")
CODES = tuple((chr(64+i//26) if i >= 26 else "") + chr(65+i % 26) for i in range(99))
DEV = tuple(c for i, c in enumerate(CODES) if i//9 in (2, 6, 10))
CONFIRM = tuple(c for c in CODES if c not in DEV)
KINDS = ("int", "str", "bytes")
RAW = {c: KINDS[i % 3] for i, c in enumerate(CODES)}
PREPARED = {c: KINDS[(i//3) % 3] for i, c in enumerate(CODES)}
SEEDS = {"dev": (193462909,), "confirm": (376041023, 568742651, 941573401)}
SIZES = (16, 256, 2048)
SHAPES = ("Unique", "Raw", "Intermediate", "Both")
CONTROLS = ("Direct", "Keys", "Cache", "Map")
BUILDS = ("3.13", "3.15")
HASH_SEED = "952731"
LIMIT = 3_800_000
INVALID = ("missing review", "malformed review", "reviewer mismatch", "source mismatch")
STATIC = ("syntax", "length", "definitions", "signature", "imports", "restricted", "load")
CASES = ("empty", "singleton", "tiny", "unique", "raw", "intermediate", "both", "uneven",
         "late", "unicode", "bytes", "integers", "collisions", "false", "boundary", "limit")
ISSUES = ("argument", "budget", "changed", "raised", "container", "length", "type", "value")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def wire(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def mark(x):
    return digest(wire(x))


def save(path, record):
    raw = wire(dict(record=record, sha256=mark(record))) + b"\n"
    need(len(raw) < LIMIT, "oversized record")
    with path.open("xb") as f:
        f.write(raw)
    print(path.name, digest(raw), len(raw), "bytes")


def read(path):
    with path.open("rb") as f:
        raw = f.read(LIMIT)
    need(len(raw) < LIMIT, "oversized record")
    record = json.loads(raw)["record"]
    need(wire(dict(record=record, sha256=mark(record))) + b"\n" == raw, "record drift")
    return record


def pin(path):
    need(path.is_file() and not path.is_symlink(), "missing or linked source")
    return digest(path.read_bytes())


def unique_pairs(pairs):
    need(len(dict(pairs)) == len(pairs), "duplicate review fields")
    return dict(pairs)


def problem(review, code, source):
    fields = {"candidate", "reviewer", "source_sha256", "status", "concern", "reasoning", "idea"}
    if (type(review) is not dict or set(review) != fields or
            not all(type(x) is str and x.isascii() for x in review.values()) or
            review["status"] not in ("pass", "reject") or
            (review["status"] == "pass" and review["concern"] != "") or
            (review["status"] == "reject" and not review["concern"].strip()) or
            not review["reasoning"].strip() or not review["idea"].strip()):
        return "malformed review"
    if review["candidate"] != code or review["reviewer"] != CODES[(CODES.index(code)+37) % 99]:
        return "reviewer mismatch"
    if review["source_sha256"] != source:
        return "source mismatch"
    return None


def reviews_from(root, submissions):
    checks = {}
    for code in CODES:
        path = root / code / "REVIEW.json"
        if path.parent.is_symlink() or path.is_symlink() or not path.is_file():
            checks[code] = "missing review"
            continue
        try:
            review = json.loads(path.read_bytes(), object_pairs_hook=unique_pairs)
        except ValueError:
            checks[code] = "malformed review"
            continue
        checks[code] = problem(review, code, submissions[code]["candidate.py"]) or review
    return checks


def manifest(entries, reviews, rejected):
    files = {name: pin(HERE / name) for name in FILES}
    need(files["PLAN.md"] == PLAN and pin(POOL / "sources.json") == PRIOR, "changed study pin")
    prior = read(POOL / "sources.json")
    apps = {code: pin(POOL / "entries" / code / "application.py") for code in CODES}
    need(apps == prior["applications"] and all(v["status"] == "ok" for v in prior["entries"].values())
         and files["frozen/first.py"] == prior["package"]["speedups/first.py"], "control drift")
    need(entries.is_dir() and set(rejected) <= set(CODES) and
         all(re.fullmatch(r"[ -~]{1,240}", s) and "|" not in s and s.strip()
             for s in rejected.values()), "entries or exclusion reason")
    submissions = {}
    for c in CODES:
        folder = entries / c
        submissions[c] = {name: pin(folder/name) if (not folder.is_symlink() and
                          (folder/name).is_file() and not (folder/name).is_symlink()) else None
                          for name in SUBMISSION}
    if isinstance(reviews, Path):
        need(reviews.is_dir(), "review directory missing")
        reviews = reviews_from(reviews, submissions)
    need(set(reviews) == set(CODES), "review coverage")
    for code, review in reviews.items():
        need(review in INVALID or not problem(review, code, submissions[code]["candidate.py"]),
             "review identity")
    return dict(format=FORMAT, prior=PRIOR, files=files, applications=apps, submissions=submissions,
                reviews=reviews, rejected=rejected)


def locked(entries):
    data = read(HERE / "sources.json")
    need(wire(data) == wire(manifest(entries, data["reviews"], data["rejected"])), "source drift")
    return data


def excluded(lock, code):
    if code in lock["rejected"]:
        return "operator exclusion"
    for name in SUBMISSION:
        if lock["submissions"][code][name] is None:
            return "missing " + name
    review = lock["reviews"][code]
    if type(review) is str:
        return review
    return "review rejected" if review["status"] == "reject" else None


def version(env):
    need(set(env) == {"python", "os", "machine", "hash_seed"} and env["hash_seed"] == HASH_SEED
         and env["os"] == "Darwin" and env["machine"] == "arm64" and
         re.fullmatch(r"3\.1[35]\.[0-9]+", env["python"]), "unsupported runtime")
    return env["python"].rsplit(".", 1)[0]


def validate_probes(record, lock):
    need(set(record) == {"stage", "source", "runtime", "slots"} and record["stage"] == "probes"
         and record["source"] == mark(lock) and set(record["slots"]) == set(CODES), "probe identity")
    for code, status in record["slots"].items():
        skip = excluded(lock, code)
        if skip:
            need(status == skip, "changed exclusion")
        elif type(status) is str:
            need(status in ("ok", *STATIC), "probe status")
        else:
            need(type(status) is dict and status and set(status) <= set(CASES)
                 and all(value in ISSUES for value in status.values()), "probe reasons")
    return version(record["runtime"])


def records(name):
    return [read(HERE / f"{name}{v}.json") for v in ("313", "315")]


def eligible(lock, checks):
    need(tuple(validate_probes(r, lock) for r in checks) == BUILDS, "probe builds")
    return tuple(code for code in CODES if all(r["slots"][code] == "ok" for r in checks))


def requests(stage):
    for app in DEV if stage == "dev" else CONFIRM:
        for seed in SEEDS[stage]:
            for n in SIZES:
                for shape, r, k in zip(SHAPES, (n, n//8, n, n//2), (n, n//8, n//8, n//8)):
                    yield dict(app=app, seed=seed, n=n, shape=shape, raw=r, keys=k)


def order(job, codes, tag):
    prefix = FORMAT + "/{app}/{seed}/{n}/{shape}/".format(**job)
    return sorted((*CONTROLS, *codes), key=lambda name: digest((prefix + name).encode("ascii")),
                  reverse=tag == BUILDS[1])


def header(lock, checks, choice):
    return dict(stage="dev" if choice is None else "confirm", source=mark(lock),
                probes=list(map(mark, checks)), selection=None if choice is None else mark(choice))


def panel_check(panel, lock, checks, choice):
    codes = eligible(lock, checks)
    if choice is not None:
        need(choice["picks"] and set(choice["picks"]) <= set(codes), "no eligible finalists")
    meta = header(lock, checks, choice)
    need({k: v for k, v in panel.items() if k != "jobs"} == meta, "registration origin")
    seen = set()
    for job, spec in zip(panel["jobs"], requests(meta["stage"]), strict=True):
        key = job["app"], job["input"]
        need(set(job) == {*spec, "input", "prepared", "answer"} and
             wire({k: job[k] for k in spec}) == wire(spec) and key not in seen and
             all(re.fullmatch("[0-9a-f]{64}", job[k]) for k in ("input", "prepared", "answer")),
             "job identity")
        seen.add(key)


def registered(lock, checks, choice):
    path = HERE / ("devjobs.json" if choice is None else "confirmjobs.json")
    panel = read(path)
    panel_check(panel, lock, checks, choice)
    return panel


def success(v):
    return type(v) is int and 0 < v < 2**63


def validate(data, lock, checks, choice, panel):
    meta = dict(header(lock, checks, choice), panel=mark(panel))
    need({k: v for k, v in data.items() if k not in ("runtime", "rows")} == meta, "call origin")
    tag = version(data["runtime"])
    need(data["runtime"] == checks[BUILDS.index(tag)]["runtime"], "different build from probes")
    codes = eligible(lock, checks) if choice is None else choice["picks"]
    for row, job in zip(data["rows"], panel["jobs"], strict=True):
        names = order(job, codes, tag)
        need(set(row) == {"job", "order", "ns"} and row["job"] == mark(job) and
             row["order"] == names and type(row["ns"]) is list and len(row["ns"]) == len(names),
             "call order or identity")
        for value in row["ns"]:
            need(success(value) or value == "import" or type(value) is list and len(value) == 2
                 and success(value[0]) and value[1] in ("raised", "changed", "wrong"), "duration")
    return tag


def pair(data, lock, checks, choice, panel):
    panel_check(panel, lock, checks, choice)
    need(tuple(validate(r, lock, checks, choice, panel) for r in data) == BUILDS, "paired builds")
    failures, rows, invalid = [], [], set()
    for i, job in enumerate(panel["jobs"]):
        times = []
        for tag, record in zip(BUILDS, data):
            row = record["rows"][i]
            methods = dict(zip(row["order"], row["ns"], strict=True))
            for name, value in methods.items():
                if not success(value):
                    failures.append((i, tag, name, value if type(value) is str else value[1]))
                    invalid.add(name)
            times.append(methods)
        rows.append((i, job, times))
    scheduled = eligible(lock, checks) if choice is None else choice["picks"]
    return rows, [c for c in scheduled if c not in invalid], failures


def choose(data, lock, checks, panel):
    rows, complete, _ = pair(data, lock, checks, None, panel)
    totals = {code: sum(t[code] for _, _, pair in rows for t in pair) for code in complete}
    ranking = sorted(complete, key=lambda c: (totals[c], CODES.index(c)))
    return dict(header(lock, checks, None), development=list(map(mark, data)),
                totals=totals, ranking=ranking, picks=ranking[:5])


def selected(lock, checks):
    choice = read(HERE / "selection.json")
    expected = choose(records("dev"), lock, checks, registered(lock, checks, None))
    need(wire(choice) == wire(expected), "development recording or selection drift")
    return choice
