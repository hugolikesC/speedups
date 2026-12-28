"""Sealed local enrollment and independent preflight. Only use trusted source files."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from random import Random
import sys

import kernels as k

HERE = Path(__file__).resolve().parent
CODES = tuple((chr(64 + i//26) if i >= 26 else "") + chr(65 + i%26) for i in range(99))
SEEDS = (802201, 624917)
VISIBLE = (1, 2)
METHODS = ("Direct", "Reset", "Converge", "Python", "Bytes", "Hand")
MODES = ("provided", "checked")
COMMON = ("PLAN.md", "README.md", "convergence.c", "native.py", "kernels.py", "protocol.py",
          "trial.py", "tables.py", "check.py", "test_trial.py")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def wire(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def fingerprint(data):
    return digest(wire(data))


def unique(pairs):
    obj = dict(pairs)
    need(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def save(path, value):
    with path.open("xb") as f:
        f.write(wire(dict(record=value, sha256=fingerprint(value))) + b"\n")


def read(path):
    obj = load(path)
    need(set(obj) == {"record", "sha256"} and obj["sha256"] == fingerprint(obj["record"]),
         "record checksum")
    return obj["record"]


def sources():
    return {name: digest((HERE / name).read_bytes()) for name in COMMON}


def freeze(base, reasons):
    need(type(reasons) is dict and set(reasons) <= set(CODES)
         and all(type(v) is str and v.strip() and v.isprintable() for v in reasons.values()),
         "expected a public single-line reason for each declared rejection")
    slots = {}
    for code in CODES:
        path = base / code / "workload.py"
        h = digest(path.read_bytes()) if path.is_file() else None
        status = "rejected" if code in reasons else ("missing" if h is None else "candidate")
        slots[code] = dict(status=status, sha256=h,
                           reason=reasons.get(code, "No workload.py" if h is None else ""))
    return dict(format="convergence-sources-v1", seeds=list(SEEDS), common=sources(), slots=slots)


def unchanged(base, frozen):
    reasons = {c: v["reason"] for c, v in frozen["slots"].items() if v["status"] == "rejected"}
    need(wire(frozen) == wire(freeze(base, reasons)), "sources or enrollment changed after freeze")


def module(base, code, h):
    path = base / code / "workload.py"
    data = path.read_bytes()
    need(digest(data) == h, code + " source mismatch")
    spec = importlib.util.spec_from_file_location("_convergence_author_" + code, path)
    mod = importlib.util.module_from_spec(spec)
    # Execute exactly the hashed source, ignoring even an existing bytecode file.
    sys.modules[spec.name] = mod
    try:
        exec(compile(data, str(path), "exec"), mod.__dict__)
    finally:
        del sys.modules[spec.name]
    return mod


def identity(table, histories):
    h = sha256()
    for count in (len(table), len(table[0]), len(histories)):
        h.update(count.to_bytes(2, "big"))
    for r in table:
        h.update(r)
    for start, p in histories:
        h.update(bytes((start,)))
        h.update(len(p).to_bytes(4, "big"))
        h.update(p)
    return h.hexdigest()


def sample(c, mod, seed):
    data = mod.cases(seed)
    need(type(data) is dict and len(data) == 1, "exactly one case")
    label, job = next(iter(data.items()))
    need(type(label) is str and 1 <= len(label) <= 80 and label.isascii()
         and label.isprintable(), "expected one short printable ASCII label")
    need(type(job) is tuple and len(job) == 2, "job pair")
    table, histories = job
    token = c.validate(table, histories)
    need(len(histories) >= 8 and sum(len(p) for _, p in histories) >= 32768, "stream too small")
    return label, table, histories, token


def probes(table):
    """Unseen combinations from this exact domain table, including empty inputs."""
    s, a = len(table[0]), len(table)
    yield ()
    for entities, mapper in ((s, lambda i: (i, b"")), (a, lambda i: (i % s, bytes((i,))))):
        for j in range(0, entities, 128):
            yield tuple(mapper(i) for i in range(j, min(j + 128, entities)))
    rng = Random(319511)
    jobs = tuple((rng.randrange(s), bytes(rng.randrange(a) for _ in range(n)))
                 for n in (1, 17, 31, 32, 33, 129, 1025))
    yield jobs + jobs[::-1]


def check_program(c, base, code, entry):
    """Only author contract failures are converted to rejected slots."""
    phase = "module import"
    try:
        mod = module(base, code, entry["sha256"])
        previous, signatures, checks = None, {}, []
        for seed in VISIBLE + SEEDS:
            phase = f"case contract at seed {seed}"
            label, table, histories, token = sample(c, mod, seed)
            phase = f"repeated generation or table stability at seed {seed}"
            need((label, table, histories) == sample(c, mod, seed)[:3], phase)
            need(previous is None or previous == (label, table), phase)
            previous = label, table
            mark = identity(table, histories)
            need(mark not in signatures.values(), "repeated stream")
            signatures[str(seed)] = mark
            phase = f"special on supplied data at seed {seed}"
            expected = k.reference(table, histories)
            k.verify(mod.special(label, table, histories), expected)
            checks.append((table, histories, token, expected))
        phase = "special on alternate valid histories"
        for jobs in probes(table):
            k.verify(mod.special(label, table, jobs), k.reference(table, jobs))
    except Exception:
        return dict(entry, status="rejected", reason=phase)
    for table, histories, token, expected in checks:
        for fn in (c.direct, c.reset, c.converge):
            k.verify(fn(token), expected)
        for fn in (k.forward, k.translated):
            k.verify(fn(table, histories), expected)
        k.counts(c, token, table, histories, expected)
    return dict(entry, status="eligible", label=label, inputs=signatures)


def preflight(c, base, frozen):
    unchanged(base, frozen)
    slots = {}
    for code in CODES:
        entry = frozen["slots"][code]
        if entry["status"] == "candidate":
            entry = check_program(c, base, code, entry)
        slots[code] = entry
    unchanged(base, frozen)
    return dict(format="convergence-eligibility-v1", frozen=fingerprint(frozen), slots=slots)


def enrolled(base, frozen, eligibility):
    unchanged(base, frozen)
    need(set(eligibility) == {"format", "frozen", "slots"}
         and eligibility["format"] == "convergence-eligibility-v1"
         and eligibility["frozen"] == fingerprint(frozen)
         and set(eligibility["slots"]) == set(CODES), "eligibility identity")
    for code, original in frozen["slots"].items():
        row = eligibility["slots"][code]
        if original["status"] != "candidate":
            need(row == original, "changed rejection or missing slot")
            continue
        need(row["sha256"] == original["sha256"] and row["status"] in ("eligible", "rejected"),
             "invalid enrollment")
        if row["status"] == "eligible":
            need(set(row) == {"status", "sha256", "reason", "label", "inputs"}
                 and row["reason"] == "" and set(row["inputs"]) == set(map(str, VISIBLE + SEEDS)),
                 "eligible slot fields")
        else:
            need(set(row) == set(original) and type(row["reason"]) is str
                 and row["reason"].isprintable() and row["reason"].strip(), "rejection reason")
