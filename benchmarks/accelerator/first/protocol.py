"""Source locks, ordered jobs, record validation and exact finalist selection."""
from fractions import Fraction
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
FORMAT = "first-v1"
FILES = ("PLAN.md", "CONTRACT.md", "driver.py", "protocol.py", "execution.py", "tables.py", "check.py")
SHARED = ("sources.json", "eligibility.json", "oracle.py", "controls.py")
CODES = tuple((chr(64+i//26) if i >= 26 else "") + chr(65+i%26) for i in range(99))
FAMILIES = ("PLAIN", "WATCH", "RANK")
FAMILY = {code: FAMILIES[i % 3] for i, code in enumerate(CODES)}
BUILDS = ("3.13", "3.15")
CONTROLS = ("Direct", "Frame", "Across", "Special")
CELLS = (("ordinary", "first"), ("adverse", "first"), ("ordinary", "full"), ("adverse", "full"))
DEVELOPMENT = (63061759, 120112169, 210582029, 375617021)
SEED = "280173"
LIMIT = 3_700_000
ERRORS = ("import", "signature", "exception", "mutation", "wrong")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def mark(data):
    return digest(wire(data))


def read(path):
    with path.open("rb") as f:
        raw = f.read(LIMIT)
    need(len(raw) < LIMIT, "oversized record")
    env = json.loads(raw)
    need(type(env) is dict and set(env) == {"record", "sha256"} and
         raw == wire(env) + b"\n" and mark(env["record"]) == env["sha256"], "invalid record")
    return env["record"]


def save(path, data):
    key = mark(data)
    raw = wire({"record": data, "sha256": key}) + b"\n"
    need(len(raw) < LIMIT, "oversized record")
    with path.open("xb") as f:
        f.write(raw)
    print(path.name, key, len(raw), "bytes")


def pin(path):
    return digest(path.read_bytes())


def descriptors():
    entries = read(HERE.parent / "eligibility.json")["entries"]
    need(set(entries) == set(CODES) and all(row["status"] == "eligible" for row in entries.values()),
         "missing previous application")
    return {key: (row["label"], row["k"]) for key, row in entries.items()}


def manifest(entries, rejected):
    need(entries.is_dir() and set(rejected) <= set(CODES) and
         all(re.fullmatch(r"[a-zA-Z0-9 _,()/.+-]{1,180}", reason)
             for reason in rejected.values()), "invalid entries or reason")
    parent = HERE.parent
    prior = read(parent / "sources.json")
    admission = read(parent / "eligibility.json")
    shared = {name: pin(parent / name) for name in SHARED}
    apps = {code: pin(parent / code / "workload.py") for code in CODES}
    need(prior["families"] == FAMILY and prior["apps"] == apps and
         all(prior["sources"][name] == shared[name] for name in ("oracle.py", "controls.py")) and
         admission["freeze"] == mark(prior), "previous application source drift")
    descriptors()
    candidates = {}
    for code in CODES:
        file = entries / code / "candidate.py"
        candidates[code] = pin(file) if file.is_file() else None
    need(any(candidates.values()), "no candidate sources")
    return dict(format=FORMAT, files={name: pin(HERE / name) for name in FILES},
                shared=shared, apps=apps, candidates=candidates, rejected=rejected)


def locked(entries):
    lock = read(HERE / "sources.json")
    need(wire(lock) == wire(manifest(entries, lock["rejected"])), "changed sources")
    return lock


def split():
    dev = set()
    for family in FAMILIES:
        codes = (code for code in CODES if FAMILY[code] == family)
        dev.update(sorted(codes, key=lambda c: digest(f"first-v1/split/{c}".encode()))[:8])
    return tuple(c for c in CODES if c in dev), tuple(c for c in CODES if c not in dev)


DEV, CONFIRM = split()


def requests(choice):
    seeds = DEVELOPMENT if choice is None else choice["seeds"]
    for code in DEV if choice is None else CONFIRM:
        for index, seed in enumerate(seeds):
            traffic, scope = CELLS[index % len(CELLS)]
            yield dict(app=code, seed=seed, traffic=traffic, scope=scope)


def header(lock, choice):
    return dict(format=FORMAT, source=mark(lock), stage="dev" if choice is None else "confirm",
                selection=None if choice is None else mark(choice))


def validate_panel(panel, lock, choice):
    need(set(panel) == {"format", "source", "selection", "stage", "jobs"} and
         {k: v for k, v in panel.items() if k != "jobs"} == header(lock, choice), "panel origin")
    labels = descriptors()
    seen = {}
    for i, (row, request) in enumerate(zip(panel["jobs"], requests(choice), strict=True)):
        code = request["app"]
        label, k = labels[code]
        frames, count = row["frames"], row["positions"]
        need(type(frames) is type(count) is int, "job dimensions")
        if request["scope"] == "first":
            need(frames == 1 and max(k, 8) <= count <= 2048, "first frame")
        else:
            need(8 <= frames <= 48 and max(1024, frames * max(8, k)) <= count <=
                 min(24000, 2048 * frames), "full job")
        for key in ("input", "answer"):
            need(re.fullmatch("[a-f0-9]{64}", row[key]), "job fingerprint")
        earlier = seen.setdefault((code, row["input"]), i)
        need(all(row[key] == panel["jobs"][earlier][key] for key in ("answer", "frames", "positions")),
             "inconsistent duplicated job")
        expected = dict(request, k=k, label=label, frames=frames, positions=count,
                        input=row["input"], answer=row["answer"], repeat=None if i == earlier else earlier)
        need(wire(row) == wire(expected), "job identity")


def panel_for(lock, choice):
    panel = read(HERE / ("devjobs.json" if choice is None else "confirmjobs.json"))
    validate_panel(panel, lock, choice)
    return panel


def version(runtime):
    short = ".".join(runtime["python"].split(".")[:2])
    need(short in BUILDS and re.fullmatch(r"3\.1[35]\.[0-9]+", runtime["python"]) and
         runtime == dict(python=runtime["python"], os="Darwin", machine="arm64", hash_seed=SEED),
         "runtime")
    return short


def order(job, probes, build):
    if job["repeat"] is not None:
        return []
    names = [*CONTROLS, *(c for c in CODES if probes.get(c) == "ok")]
    base = "first-v1/order/{app}/{seed}/{traffic}/{scope}/".format(**job)
    return sorted(names, key=lambda name: digest((base + name).encode()), reverse=build == BUILDS[1])


def slots(choice):
    return CODES if choice is None else tuple(choice["picks"])


def skipped(lock, code):
    if code in lock["rejected"]:
        return "excluded"
    if lock["candidates"][code] is None:
        return "missing"
    return None


def validate(record, lock, choice, panel):
    expected = dict(header(lock, choice), panel=mark(panel))
    need({k: v for k, v in record.items() if k not in ("runtime", "probes", "results")} == expected,
         "record origin")
    build = version(record["runtime"])
    probes = record["probes"]
    need(set(probes) == set(slots(choice)), "entry slots")
    for code, status in probes.items():
        why = skipped(lock, code)
        need(status == why if why else status in ("ok", *ERRORS), "probe status")
    for result, job in zip(record["results"], panel["jobs"], strict=True):
        names = order(job, probes, build)
        need(set(result) == {"job", "order", "ns"} and wire(result["job"]) == wire(job) and
             result["order"] == names and type(result["ns"]) is list and
             len(result["ns"]) == len(names), "call schedule or identity")
        for value in result["ns"]:
            need((type(value) is int and 0 < value < 2**63) or value in ERRORS, "duration or failure")
    return build


def pair(records, lock, choice, panel):
    """Return comparable jobs, eligible candidates and all exclusions."""
    need(tuple(validate(r, lock, choice, panel) for r in records) == BUILDS,
         "supply 3.13 then 3.15")
    eligible = set(slots(choice))
    problems = []
    for build, r in zip(BUILDS, records):
        for code, status in r["probes"].items():
            if status != "ok":
                eligible.discard(code)
                problems.append((build, code, "probes", status))
    rows = []
    for i, outcomes in enumerate(zip(*(r["results"] for r in records))):
        job = outcomes[0]["job"]
        if job["repeat"] is not None:
            continue
        times = [dict(zip(r["order"], r["ns"])) for r in outcomes]
        drop = False
        for build, methods in zip(BUILDS, times):
            for name, value in methods.items():
                if type(value) is str:
                    problems.append((build, name, str(i), value))
                    if name in CONTROLS:
                        drop = True
                    else:
                        eligible.discard(name)
        if not drop:
            for methods in times:
                methods["Generic"] = min(methods[key] for key in CONTROLS[:3])
                methods["Best"] = min(methods[key] for key in CONTROLS)
            rows.append((i, job, times))
    return rows, [c for c in slots(choice) if c in eligible], problems


def ranking(rows, eligible):
    def key(code):
        by_build = [[Fraction(t[b]["Generic"], t[b][code]) for _, _, t in rows]
                    for b in range(len(BUILDS))]
        return min(map(prod, by_build)), min(map(min, by_build)), -CODES.index(code)
    need(rows, "no comparable jobs")
    return sorted(eligible, key=key, reverse=True)


def choose(records, lock, panel):
    rows, eligible, _ = pair(records, lock, None, panel)
    need(eligible and all(any((j["traffic"], j["scope"]) == cell for _, j, _ in rows)
                          for cell in CELLS), "empty development cell or no qualifying candidate")
    overall = ranking(rows, eligible)
    families = {fam: ranking([r for r in rows if FAMILY[r[1]["app"]] == fam], eligible)
                for fam in FAMILIES}
    picks = list(dict.fromkeys([*overall[:3], *(codes[0] for codes in families.values()), *overall]))[:6]
    choice = dict(format=FORMAT, source=mark(lock), development=list(map(mark, records)),
                  overall=overall, families=families, picks=picks)
    key = mark(choice)
    seeds = []
    counter = 0
    while len(seeds) < 12:
        seed = int(digest(f"first-v1/seeds/{key}/{counter}".encode()), 16)
        seed = seed % 1_000_000_000 + 1_000_000_000
        if seed not in seeds:
            seeds.append(seed)
        counter += 1
    return dict(choice, seeds=seeds)


def development():
    return [read(HERE / name) for name in ("dev313.json", "dev315.json")]


def selected(lock):
    choice = read(HERE / "selection.json")
    need(wire(choice) == wire(choose(development(), lock, panel_for(lock, None))),
         "changed selection")
    return choice
