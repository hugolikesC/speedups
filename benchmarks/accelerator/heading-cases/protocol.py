"""Offline verification, frozen synthetic inputs and paired comparisons."""
from fractions import Fraction
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import re
from statistics import median

from gate import prefer_reference

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "headings"
PREVIOUS = {
    "oracle.py": "bd9f12d633fecd6fd87fe20e583245910380cfa357e86515e7b832043d8fd793",
    "selection.json": "931e63894d00ab02e2bc752fdc5d02f9b4488be297a7a5d2b1b81283e3936a7e",
    "reference.py": "54283c9c30f147918992a6ea04cf20e1de3b07c6b234e9a9fb9072fd3d6bb3d2",
    "entries/DL/candidate.py": "2b42aa92777a80a15ff727a4a47cc5b08066c5e1a3f2080d0a7b73ba0e0eb72e",
}
PLAN = "fd7c88170066cbc60600ccb32f17cc2b0495d486ef411d2db113d93dca5fc2c7"
GATE = "2b4bb5460701df679d4265007243fea4552c962aae627a6a2ee3fbf89991d13a"
FILES = ("PLAN.md", "gate.py", "driver.py", "worker.py", "protocol.py", "tables.py", "check.py")
CASES = tuple("D"+chr(i) for i in range(65, 80))
ARMS = ("Reference", "DL", "Gate")
MODES = ("Cold", "Loaded", "Prepared")
BUILDS = ("313", "315")
FORMAT = "heading-cases-1"
SEED = 723863
FAILURES = ("worker", "timeout", "raised", "shape", "wrong", "changed", "imports")
HALF = Fraction(1, 2)
FLOOR = Fraction(10, 11)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def key(obj):
    return digest(wire(obj))


def encode_answer(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf8", "surrogatepass")


def blob(path):
    need(path.is_file() and path.resolve() == path, "expected a regular file within the source tree")
    return path.read_bytes()


def save(name, data):
    raw = wire(dict(record=data, sha256=key(data)))+b"\n"
    need(len(raw) < 1_000_000, "oversized record")
    with (ROOT / name).open("xb") as f:
        f.write(raw)
    print(name, key(data), len(raw), "bytes")


def read(name):
    raw = blob(ROOT / name)
    need(len(raw) < 1_000_000, "oversized record")
    data = json.loads(raw)["record"]
    need(raw == wire(dict(record=data, sha256=key(data)))+b"\n", "changed record " + name)
    return data


def fields(pairs):
    obj = dict(pairs)
    need(len(pairs) == len(obj), "duplicate input key")
    return obj


def expand(raw):
    data = json.loads(raw.decode("utf8"), object_pairs_hook=fields)
    need(type(data) is dict and set(data) == {"title", "reason", "prefix", "cycle", "suffix", "idea"},
         "wrong case fields")
    for s in data.values():
        need(type(s) is str and all(c in "\t\r\n" or ord(c) >= 32 and not 127 <= ord(c) < 160
                                   for c in s), "invalid case string")
        s.encode("utf8")
    need(data["cycle"] and all(data[k].strip() for k in ("title", "reason", "idea")), "empty field")
    n = len(data["cycle"].encode("utf8"))
    k = (65536+n-1)//n
    return data["prefix"] + data["cycle"]*k + data["suffix"], k, n, data["title"]


def setup():
    prior = {name: blob(PRIOR / name) for name in PREVIOUS}
    need({name: digest(raw) for name, raw in prior.items()} == PREVIOUS, "previous study changed")
    need(json.loads(prior["selection.json"])["record"]["winner"] == "DL", "wrong choice")
    files = {name: digest(blob(ROOT / name)) for name in FILES}
    need(files["PLAN.md"] == PLAN and files["gate.py"] == GATE, "plan or gate changed")
    ref, dl = prior["reference.py"], prior["entries/DL/candidate.py"]
    sources = dict(Reference=ref, DL=dl, Gate=(blob(ROOT / "gate.py"), ref, dl))
    # Only the exact pinned independent oracle executes in this parent.
    oracle = {"__name__": "pinned_oracle"}
    exec(compile(prior["oracle.py"], "<oracle>", "exec"), oracle)
    panels, audit = {}, {}

    def add(name, text, expected, details):
        output = encode_answer(expected)
        audit[name] = dict(details, answer=digest(output))
        panels[name] = text, json.loads(output.decode("utf8", "surrogatepass"))

    probes = oracle["probes"]()
    add("Probe", probes, tuple(map(oracle["lines"], probes)), dict(pages=len(probes), input=key(probes)))
    for code in CASES:
        raw = blob(ROOT / "cases" / code / "case.json")
        text, k, cycle, title = expand(raw)
        answer = oracle["lines"](text)
        add(code, text, answer, dict(title=title, file=digest(raw), cycle_bytes=cycle, repeats=k,
                                    bytes=len(text.encode()), characters=len(text), input=digest(text.encode()),
                                    headings=len(answer), route="Reference" if prefer_reference(text) else "DL"))
    lock = dict(format=FORMAT, seed=SEED, files=files, prior=PREVIOUS, cases=audit)
    return lock, panels, sources


def schedule(build, probe=False):
    if probe:
        for arm in ARMS if build == "313" else reversed(ARMS):
            yield "Probe", "Probe", 0, arm
        return
    for code in CASES:
        for mode in MODES:
            for n, order in enumerate(permutations(ARMS)):
                for arm in order if build == "313" else reversed(order):
                    yield code, mode, n, arm


def expects_re(mode, arm, route):
    return mode == "Loaded" or arm == "Reference" or (
        arm == "Gate" and (mode in ("Prepared", "Probe") or route == "Reference"))


def header(lock, build, rt, probes):
    need(build in BUILDS and re.fullmatch(r"3\." + build[1:] + r"\.[0-9]+", rt["python"]),
         "wrong interpreter")
    expected = dict(python=rt["python"], os="Darwin", machine="arm64", gil=True)
    need(wire(expected) == wire(rt), "runtime settings")
    if probes:
        need(len(probes) == 2 and probes[BUILDS.index(build)]["runtime"] == expected and
             all(r["status"] == "ok" for pr in probes for r in pr["rows"]), "qualification failed")
    return dict(format=FORMAT, build=build, runtime=expected, source=key(lock),
                stage="run" if probes else "probe", probes=list(map(key, probes)))


def validate(data, lock, build, probes=()):
    h = header(lock, build, data["runtime"], probes)
    rows = data["rows"]
    need(wire(data) == wire(dict(h, rows=rows)) and len(rows) == (810 if probes else 3),
         "record header or row count")
    stopped = set()
    for row, (code, mode, n, arm) in zip(rows, schedule(build, not probes)):
        status, ns, answer, loaded = (row[k] for k in ("status", "ns", "answer", "re_loaded"))
        need(wire(row) == wire(dict(case=code, mode=mode, round=n, arm=arm, status=status, ns=ns,
                                    answer=answer, re_loaded=loaded)), "order or schema")
        ident = code, mode, arm
        if ident in stopped:
            need(status == "stopped", "missing omission")
        elif status != "ok":
            need(status in FAILURES, "unexpected omission")
            stopped.add(ident)
        if status in ("worker", "timeout", "raised", "stopped"):
            need(ns is None and loaded is None and answer is None, "incomplete call fields")
            continue
        need((type(ns) is int and ns > 0) if probes else ns is None, "duration")
        case = lock["cases"][code]
        need(type(loaded) is bool and (status == "imports") ==
             (loaded != expects_re(mode, arm, case.get("route"))), "import boundary")
        need(status != "changed" or mode == "Prepared", "unexpected result change")
        if status == "ok":
            need(answer == case["answer"], "answer mismatch")
        elif status == "wrong":
            need(re.fullmatch("[0-9a-f]{64}", answer) and answer != case["answer"], "wrong answer")
        else:
            need(answer is None, "unexpected answer")
    return data


def archive(through="run"):
    lock, panels, sources = setup()
    need(wire(read("registration.json")) == wire(lock), "registration drift")
    probes, runs = [], []
    if through != "register":
        probes = [validate(read(f"probe{b}.json"), lock, b) for b in BUILDS]
    if through == "run":
        runs = [validate(read(f"py{b}.json"), lock, b, probes) for b in BUILDS]
    return lock, panels, sources, probes, runs


def ratios(x, y):
    return [Fraction(a, b) for a, b in zip(x, y)] if len(x) == len(y) == 6 else []


def cells(records):
    for record in records:
        groups = {(code, mode): {arm: [] for arm in ARMS} for code in CASES for mode in MODES}
        for row in record["rows"]:
            if row["status"] == "ok":
                groups[row["case"], row["mode"]][row["arm"]].append(row["ns"])
        for (code, mode), values in groups.items():
            r, d, g = map(values.get, ARMS)
            primary, routed, additional = ratios(r, d), ratios(r, g), ratios(d, g)
            severe = bool(primary) and median(primary) <= HALF
            passed = (median(additional) >= (2 if severe else FLOOR)
                      if primary and additional else None)
            yield dict(code=code, build=record["build"], mode=mode, times=values, primary=primary,
                       routed=routed, additional=additional, severe=severe, passed=passed)


def verdict(rows):
    if len(rows) != 90 or any(row["passed"] is None for row in rows):
        return "inconclusive"
    if not any(row["severe"] for row in rows):
        return "unevaluated"
    return "passed" if all(row["passed"] for row in rows) else "failed"
