"""Frozen corpus, schedules and archival checks. No candidate code runs here."""
import ast
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median

import oracle

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "real-docs"
PRIOR_PINS = {
    "corpus.json": "b6514227dadec59d71395b2720af5198504e0d3ba1c07889a1832f2cb2d3cf87",
    "corpus.py": "5f3e6e152b8b6873a7ef42f52b255d9353966864e716b82f8b93ef16758216dd",
    "workload.py": "a4953f7e9f8382a6cb8c0808efb552b89e1ab73d19b551cd78b99dad963851d2",
}
PLAN = "d0c7a27c26c5733e585dba7d9cdc008e34d8f791b7fdbcdb87278575d1e5ad88"
REFERENCE = "54283c9c30f147918992a6ea04cf20e1de3b07c6b234e9a9fb9072fd3d6bb3d2"
FILES = ("PLAN.md", "reference.py", "driver.py", "oracle.py", "protocol.py",
         "worker.py", "tables.py", "check.py")
FORMAT = "headings-1"
BUILDS = ("313", "315")
CODES = tuple("D" + chr(65+i) for i in range(15))
REF = "Reference"
ARMS = (REF, *CODES)
SEED = 391627
LIMIT = 1_000_000
ERRORS = ("timeout", "worker", "raised", "wrong", "shape")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def key(data):
    return digest(wire(data))


def fingerprint(answer):
    return digest(json.dumps(answer, ensure_ascii=False, separators=(",", ":")).encode(
        "utf8", "surrogatepass"))


def blob(path):
    need(path.is_file() and path.resolve() == path, "expected a regular study file")
    return path.read_bytes()


def save(name, data):
    seal = key(data)
    raw = wire(dict(record=data, sha256=seal)) + b"\n"
    need(len(raw) < LIMIT, "oversized record")
    with (ROOT / name).open("xb") as f:
        f.write(raw)
    print(name, seal, len(raw), "bytes")


def read(name):
    raw = blob(ROOT / name)
    need(len(raw) < LIMIT, "oversized record")
    data = json.loads(raw)
    obj = data["record"]
    need(raw == wire(dict(record=obj, sha256=key(obj)))+b"\n",
         "encoding or seal changed in " + name)
    return obj


def scanner(arm):
    need(arm in ARMS, "unknown arm")
    return blob(ROOT / ("reference.py" if arm == REF else f"entries/{arm}/candidate.py"))


def lint(raw):
    """Basic contract checks. The operator must separately examine every submission."""
    need(len(raw.decode("utf8").splitlines()) <= 90, "source length")
    mod = ast.parse(raw)
    need(any(isinstance(n, ast.FunctionDef) and n.name == "headings" for n in mod.body),
         "missing headings")
    for n in ast.walk(mod):
        if isinstance(n, ast.Import):
            need(all(alias.name == "re" for alias in n.names), "other import")
        if isinstance(n, ast.ImportFrom):
            need(n.module == "re" and not n.level, "other import")
        if isinstance(n, ast.Name):
            need(n.id not in {"exec", "eval", "open", "input", "__import__", "globals", "locals",
                              "getattr", "setattr", "delattr", "vars", "breakpoint"}, "reflection or I/O")
        need(not isinstance(n, ast.Global), "state declaration")


def manifests():
    need(all(digest(blob(PRIOR / k)) == h for k, h in PRIOR_PINS.items()), "prior source changed")
    files = json.loads(blob(PRIOR / "corpus.json"))["files"]
    sets = {s: {} for s in ("dev", "confirm")}
    for name, pin in sorted(files.items()):
        sets["dev" if int(pin, 16) % 3 == 0 else "confirm"][name] = pin
    need(tuple(map(len, sets.values())) == (980, 2003) and
         not set(sets["dev"].values()).intersection(sets["confirm"].values()), "corpus split")
    return sets


def probe_case():
    pages = oracle.probes()
    results = tuple(map(oracle.lines, pages))
    return dict(pages=len(pages), input=key(pages), answer=fingerprint(results))


def summary(names, rows):
    need(len(names) == len(rows), "page count")
    for size, count, fingerprint in rows:
        need(type(size) is int and size >= 0 and type(count) is int and count >= 0 and
             re.fullmatch("[0-9a-f]{64}", fingerprint) and
             ((count == 0) == (fingerprint == key(()))), "invalid heading index")
    return dict(pages=len(rows), input=key(list(names.items())), answer=key([r[2] for r in rows]),
                headings=sum(r[1] for r in rows), empty=sum(r[1] == 0 for r in rows),
                bytes=sum(r[0] for r in rows), rows=rows)


def panel(names, documents):
    pages = tuple(documents[name] for name in names)
    answers = tuple(map(oracle.lines, pages))
    rows = []
    for pin, page, answer in zip(names.values(), pages, answers):
        data = page.encode("utf8")
        need(digest(data) == pin, "page bytes changed")
        rows.append([len(data), len(answer), fingerprint(answer)])
    return pages, answers, summary(names, rows)


def registration(cases):
    files = {name: digest(blob(ROOT / name)) for name in FILES}
    need(files["PLAN.md"] == PLAN and files["reference.py"] == REFERENCE, "plan or reference changed")
    submissions = {}
    for code in CODES:
        raw = scanner(code)
        lint(raw)
        submissions[code] = {n: digest(blob(ROOT / "entries" / code / n))
                             for n in ("candidate.py", "README.md", "check.py")}
    panels = {s: summary(names, cases[s]["rows"]) for s, names in manifests().items()}
    need(sum(case["bytes"] for case in panels.values()) == 15_402_531, "corpus size")
    return dict(format=FORMAT, files=files, entries=submissions, prior=PRIOR_PINS, seed=SEED,
                cases=dict(probe=probe_case(), **panels))


def locked():
    lock = read("registration.json")
    need(wire(lock) == wire(registration(lock["cases"])), "registration drift")
    return lock


def schedule(stage, build, pick=None):
    reverse = build == "315"
    if stage == "probe":
        yield 0, ARMS[::-1] if reverse else ARMS
    elif stage == "dev":
        base = (0, 1, 15, 2, 14, 3, 13, 4, 12, 5, 11, 6, 10, 7, 9, 8)
        for r in range(16):
            arms = tuple(ARMS[(i+r) % 16] for i in base)
            yield r, arms[::-1] if reverse else arms
    else:
        need(stage == "confirm" and pick in CODES, "selection required")
        for r in range(12):
            yield r, (pick, REF) if (r + reverse) % 2 else (REF, pick)


def samples(record, arm):
    return [row["ns"] for row in record["rows"] if row["arm"] == arm]


def complete(record, arm):
    entries = [r for r in record["rows"] if r["arm"] == arm]
    return bool(entries) and all(r["status"] == "ok" for r in entries)


def paired(record, arm):
    if not complete(record, REF) or not complete(record, arm):
        return []
    return [Fraction(a, b) for a, b in zip(samples(record, REF), samples(record, arm))]


def available(stage, probes):
    return {arm for arm in ARMS if stage == "probe" or all(complete(p, arm) for p in probes)}


def header(stage, build, runtime, lock, probes, choice):
    need(build in BUILDS and re.fullmatch(r"3\." + build[1:] + r"\.[0-9]+", runtime["python"]),
         "unexpected interpreter")
    expected = dict(python=runtime["python"], machine="arm64", os="Darwin", gil=True)
    need(wire(runtime) == wire(expected) and (not probes or
         runtime == probes[BUILDS.index(build)]["runtime"]), "runtime mismatch")
    case = lock["cases"][stage]
    return dict(format=FORMAT, stage=stage, build=build, runtime=expected, source=key(lock),
                probes=list(map(key, probes)), selection=key(choice) if choice else None,
                input=case["input"], expected=case["answer"])


def validate(data, stage, build, lock, probes=(), choice=None):
    h = header(stage, build, data["runtime"], lock, probes, choice)
    need(wire(data) == wire(dict(h, rows=data["rows"])), "record header")
    eligible, stopped = available(stage, probes), set()
    i = 0
    for r, arms in schedule(stage, build, choice and choice["winner"]):
        for arm in arms:
            row = data["rows"][i]
            status, ns, answer = row["status"], row["ns"], row["answer"]
            need(wire(row) == wire(dict(round=r, arm=arm, status=status, ns=ns, answer=answer)),
                 "round or arm order")
            skip = "excluded" if arm not in eligible else "stopped" if arm in stopped else ""
            if skip:
                need(status == skip, "incorrect exclusion")
            else:
                need(status == "ok" or status in ERRORS, "unexplained omission")
                if status != "ok":
                    stopped.add(arm)
            if skip or stage == "probe" or status in ("timeout", "worker"):
                need(ns is None, "unexpected clock reading")
            else:
                need(type(ns) is int and ns > 0, "invalid duration")
            if status == "ok":
                need(answer == h["expected"], "answer fingerprint")
            elif status == "wrong":
                need(re.fullmatch("[0-9a-f]{64}", answer) and answer != h["expected"], "wrong answer")
            else:
                need(answer is None, "unexpected answer")
            i += 1
    need(i == len(data["rows"]), "schedule length")
    return data


def records(stage, lock, probes=(), choice=None):
    return [validate(read(stage+b+".json"), stage, b, lock, probes, choice) for b in BUILDS]


def select(lock, probes, dev):
    scores = {c: sorted(median(paired(d, c)) for d in dev) for c in CODES
              if all(complete(d, c) and complete(d, REF) for d in dev)}
    ranked = sorted(scores, key=lambda c: (-scores[c][0], -scores[c][1], c))
    return dict(format=FORMAT, source=key(lock), probes=list(map(key, probes)),
                development=list(map(key, dev)), ranking=ranked, winner=ranked[0] if ranked else None)


def frozen(lock, probes, dev):
    choice = read("selection.json")
    need(wire(choice) == wire(select(lock, probes, dev)), "choice differs from development")
    return choice


def archive(through="confirm"):
    lock, probes, dev, choice, confirm = locked(), [], [], None, []
    if through != "register":
        probes = records("probe", lock)
    if through in ("dev", "select", "confirm"):
        dev = records("dev", lock, probes)
    if through in ("select", "confirm"):
        choice = frozen(lock, probes, dev)
    if through == "confirm":
        if choice["winner"]:
            confirm = records("confirm", lock, probes, choice)
        else:
            need(not any((ROOT / f"confirm{b}.json").exists() for b in BUILDS),
                 "confirmation without qualified choice")
    return lock, probes, dev, choice, confirm
