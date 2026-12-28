"""Enrollment, deterministic three-way runs, exact selection and replay."""
from hashlib import sha256
import importlib.util
from itertools import permutations
from fractions import Fraction
from math import prod
from pathlib import Path
import json
import re
import sys

from audit import invoke, exercise, require, Fault
import engines
import development

HERE = Path(__file__).resolve().parent
FORMAT = "stream-contest-1"
SOURCES = ("PLAN.md", "engines.py", "development.py", "confirmation.py", "audit.py",
           "protocol.py", "driver.py", "tables.py", "check.py")
CODES = tuple((chr(64+i//26) if i >= 26 else "")+chr(65+i%26) for i in range(99))
BUILDS = ("3.13", "3.15")
SEED = "280173"
LIMIT = 3_500_000


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def mark(data):
    return sha256(wire(data)).hexdigest()


def save(path, data):
    key = mark(data)
    raw = wire(dict(record=data, sha256=key))+b"\n"
    require(len(raw) < LIMIT, "record too large")
    with path.open("xb") as file:
        file.write(raw)
    print(path.name, key, len(raw), "bytes")


def read(path):
    raw = path.read_bytes()
    require(len(raw) < LIMIT, "oversized file")
    obj = json.loads(raw)
    require(raw == wire(obj)+b"\n" and set(obj) == {"record", "sha256"}
            and obj["sha256"] == mark(obj["record"]), "invalid record")
    return obj["record"]


def commit(path, data):
    if path.exists():
        require(wire(read(path)) == wire(data), "changed " + path.name)
    else:
        save(path, data)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def manifest(base, reject):
    require(base.is_dir() and set(reject) <= set(CODES) and
            all(re.fullmatch(r"[A-Za-z0-9 _,./+-]{1,180}", reason) for reason in reject.values()),
            "invalid entry root or rejection")
    entries = {}
    for code in CODES:
        path = base/code/"kernel.py"
        entries[code] = pin(path) if path.is_file() else None
    require(any(entries.values()), "no entries")
    return dict(format=FORMAT, files={name: pin(HERE/name) for name in SOURCES},
                entries=entries, excluded=reject, seed=development.SEED)


def locked(base):
    lock = read(HERE/"sources.json")
    require(wire(lock) == wire(manifest(base, lock["excluded"])), "changed sources")
    return lock


def factory(base, code, digest):
    path = base/code/"kernel.py"
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, "changed kernel")
    spec = importlib.util.spec_from_file_location("_stream_kernel_"+code, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    try:
        exec(compile(raw, str(path), "exec", dont_inherit=True), mod.__dict__)
    finally:
        del sys.modules[spec.name]
    require(callable(getattr(mod, "make", None)), "missing make")
    return mod.make


def cases(selection=None):
    if selection is None:
        jobs = tuple(development.jobs())
    else:
        import confirmation
        jobs = tuple(confirmation.jobs(selection["seeds"]))
    observed, prepared = {}, []
    for job in jobs:
        answer = engines.reference(job)
        require(job.name not in observed and job.name.split("/")[0] == job.mode, "job names")
        total = sum(len(items) for items, _ in job.frames)
        n = len(job.frames)
        replacements = sum(len(changes) for _, changes in job.frames)
        observed[job.name] = dict(mode=job.mode, k=job.k, capacity=job.capacity, frames=n,
                                  inputs=total, changes=replacements,
                                  input=mark([None if job.initial is None else list(job.initial.items()),
                                              job.k, job.capacity,
                                              [(items, list(edits.items())) for items, edits in job.frames]]),
                                  output=mark(answer))
        prepared.append((job, answer))
    return observed, prepared


def error(where, exc):
    reason = str(exc) if type(exc) is Fault else type(exc).__name__
    return dict(status="failed", where=where,
                reason=reason if re.fullmatch("[a-zA-Z0-9 _-]{1,80}", reason) else "Exception")


def admit_one(lock, base, code, prepared):
    digest = lock["entries"][code]
    if code in lock["excluded"]:
        return dict(status="excluded", reason=lock["excluded"][code])
    if digest is None:
        return dict(status="missing")
    where = "import"
    try:
        make = factory(base, code, digest)
        where = "contract probes"
        exercise(make)
        for job, answer in prepared:
            where = job.name
            invoke(make, job, answer)
    except (Exception, SystemExit) as exc:
        return error(where, exc)
    return dict(status="eligible")


def controls(prepared):
    for method in (engines.Direct, engines.Bounded):
        exercise(method)
        for job, answer in prepared:
            invoke(method, job, answer)


def preflight(lock, base):
    panel, prepared = cases()
    controls(prepared)
    return dict(format=FORMAT, frozen=mark(lock), panel=panel,
                entries={code: admit_one(lock, base, code, prepared) for code in CODES})


def failed(row):
    return (set(row) == {"status", "where", "reason"} and row["status"] == "failed"
            and re.fullmatch("[a-zA-Z0-9 _/-]{1,90}", row["where"]) and
            re.fullmatch("[a-zA-Z0-9 _-]{1,80}", row["reason"]))


def registered(lock):
    admission = read(HERE/"admission.json")
    require(set(admission) == {"format", "frozen", "entries", "panel"} and
            admission["format"] == FORMAT and admission["frozen"] == mark(lock)
            and set(admission["entries"]) == set(CODES) and wire(admission["panel"]) == wire(cases()[0]),
            "changed admission")
    for code, row in admission["entries"].items():
        if code in lock["excluded"]:
            require(row == dict(status="excluded", reason=lock["excluded"][code]), "exclusion")
        elif lock["entries"][code] is None:
            require(row == dict(status="missing"), "missing")
        else:
            require(row == dict(status="eligible") or failed(row), "admission result")
    return admission


def order(code, job):
    key = f"{FORMAT}/{code}/{job}/"
    rows = ["".join(p) for p in permutations("012")]
    return [min(rows, key=lambda r: mark(key+"warm/"+r)), *sorted(rows, key=lambda r: mark(key+r))]


def run(code, base, lock, admission, prepared, tick):
    prior = admission["entries"][code]
    if prior["status"] != "eligible":
        return prior
    try:
        fn = factory(base, code, lock["entries"][code])
    except (Exception, SystemExit) as exc:
        return error("import", exc)
    try:
        exercise(fn)
    except (Exception, SystemExit) as exc:
        return error("contract probes", exc)
    methods = engines.Direct, engines.Bounded, fn
    # Complete functional pass before scoring any stream for this entry.
    for job, answer in prepared:
        try:
            invoke(fn, job, answer)
        except (Exception, SystemExit) as exc:
            return error(job.name + "/check", exc)
    rows = {}
    for job, answer in prepared:
        schedule = order(code, job.name)
        ns = []
        for step, seq in enumerate(schedule):
            sample = []
            for digit in seq:
                try:
                    cell = invoke(methods[int(digit)], job, answer, tick)
                except (Exception, SystemExit) as exc:
                    if digit != "2":
                        raise
                    return error(job.name + "/" + str(step), exc)
                sample.append(cell)
            ns.append(sample)
        rows[job.name] = dict(order=schedule, ns=ns)
    return dict(status="ok", jobs=rows)


def subset(batch, selection):
    if selection is not None:
        require(batch == "1/1", "one complete confirmation record")
        return tuple(selection["codes"])
    require(re.fullmatch(r"[1-9][0-9]?/(1|3|9|11|33)", batch), "batch syntax")
    i, n = map(int, batch.split("/"))
    require(i <= n and len(CODES) % n == 0, "batch range")
    count = len(CODES)//n
    return CODES[(i-1)*count:i*count]


def header(lock, admission, selection, panel, runtime, batch, entries):
    return dict(format=FORMAT, frozen=mark(lock), admission=mark(admission),
                phase="confirm" if selection else "dev", selection=mark(selection) if selection else None,
                panel=panel, runtime=runtime, batch=batch, parts={}, entries=entries,
                sequence=list(subset(batch, selection)))


def measure(lock, admission, selection, base, batch, runtime, tick, progress=None):
    panel, prepared = cases(selection)
    controls(prepared)
    entries = {}
    for code in subset(batch, selection):
        row = run(code, base, lock, admission, prepared, tick)
        entries[code] = row
        if progress:
            progress(code, row)
    return header(lock, admission, selection, panel, runtime, batch, entries)


def validate(data, lock, admission, selection):
    panel = cases(selection)[0]
    env, batch = data["runtime"], data["batch"]
    expect = header(lock, admission, selection, panel, env, batch, {})
    require(set(data) == set(expect) and wire(dict(data, parts={}, entries={})) == wire(expect)
            and set(data["entries"]) == set(data["sequence"]), "record header")
    require(set(env) == {"python", "os", "machine", "hash_seed"} and env["os"] == "Darwin"
            and env["machine"] == "arm64" and env["hash_seed"] == SEED and
            re.fullmatch(r"3\.(13|15)\.[0-9]+", env["python"]), "record runtime")
    for code, item in data["entries"].items():
        reg = admission["entries"][code]
        if reg["status"] != "eligible":
            require(item == reg, "changed rejection")
        elif item["status"] == "failed":
            require(failed(item), "failure record")
        else:
            require(set(item) == {"status", "jobs"} and item["status"] == "ok" and
                    set(item["jobs"]) == set(panel), "job coverage")
            for key, row in item["jobs"].items():
                require(set(row) == {"order", "ns"} and row["order"] == order(code, key)
                        and type(row["ns"]) is list and len(row["ns"]) == 7, "order")
                for sample in row["ns"]:
                    require(type(sample) is list and len(sample) == 3 and
                            all(type(pair) is list and len(pair) == 2 and
                                all(type(v) is int for v in pair) and 0 < pair[1] <= pair[0] < 2**63
                                for pair in sample), "durations")
    pieces = data["parts"]
    require(type(pieces) is dict, "parts")
    if pieces:
        require(selection is None and batch == "1/1" and len(pieces) in (3, 9, 11, 33), "parts")
        for i in range(len(pieces)):
            part = f"{i+1}/{len(pieces)}"
            rows = {code: data["entries"][code] for code in subset(part, None)}
            require(pieces[part] == mark(header(lock, admission, None, panel, env, part, rows)),
                    "joined digest")
    return env["python"].rsplit(".", 1)[0]


def join(parts, lock, admission):
    n = len(parts)
    require(n in (3, 9, 11, 33), "batch count")
    env = parts[0]["runtime"]
    combined = header(lock, admission, None, cases()[0], env, "1/1", {})
    for part in parts:
        validate(part, lock, admission, None)
        key = part["batch"]
        require(key.endswith(f"/{n}") and key not in combined["parts"] and env == part["runtime"],
                "overlap or build disagreement")
        combined["parts"][key] = mark(part)
        combined["entries"].update(part["entries"])
    validate(combined, lock, admission, None)
    return combined


def replay(data, lock, admission, selection, base):
    validate(data, lock, admission, selection)
    dev = cases()[1]
    jobs = cases(selection)[1] if selection else dev
    controls(jobs)
    for code in data["sequence"]:
        if sys.version_info[:2] == (3, 13):
            require(admit_one(lock, base, code, dev) == admission["entries"][code], "admission " + code)
        actual = run(code, base, lock, admission, jobs, None)
        kept = data["entries"][code]
        if actual["status"] == "ok":
            require(kept["status"] == "ok", "unreproduced failure " + code)
        else:
            require(kept == actual, "different failure " + code)


def median(row, boundary=0):
    times = []
    for digit in "012":
        readings = sorted(trial[seq.index(digit)][boundary]
                          for seq, trial in zip(row["order"][1:], row["ns"][1:]))
        times.append(readings[2]+readings[3])
    return tuple(times)


def ratio(times):
    return Fraction(min(times[:2]), times[2])


def complete(records):
    return [code for code in records[0]["sequence"] if
            all(x["entries"][code]["status"] == "ok" for x in records)]


def ranking(records, mode=None):
    values = {}
    for code in complete(records):
        ratios = [[ratio(median(row)) for name, row in data["entries"][code]["jobs"].items()
                   if mode is None or data["panel"][name]["mode"] == mode] for data in records]
        values[code] = min(prod(r) for r in ratios), min(min(r) for r in ratios)
    return sorted(values, key=lambda code: (values[code], -CODES.index(code)), reverse=True)


def choose(records):
    broad = ranking(records)
    require(broad, "no complete development results")
    champions = {mode: ranking(records, mode)[0] for mode in engines.MODES}
    chosen = list(dict.fromkeys([*broad[:2], *champions.values(), *broad]))[:6]
    decision = dict(format=FORMAT, development=list(map(mark, records)), order=broad,
                    champions=champions, codes=chosen)
    seeds = []
    i = 0
    while len(seeds) < 2:
        seed = 10000000 + int(mark([decision, i]), 16) % (2**31-10000000)
        if seed not in seeds:
            seeds.append(seed)
        i += 1
    return dict(decision, seeds=seeds)


def pair(paths, lock, admission, selection):
    require(len(paths) == 2, "expect paired files")
    records = [read(path) for path in paths]
    for data, tag in zip(records, BUILDS):
        require(validate(data, lock, admission, selection) == tag and data["batch"] == "1/1",
                "expected complete 3.13 then 3.15")
    require(set(records[0]["parts"]) == set(records[1]["parts"]), "different batch partitioning")
    return records


def decision(lock, admission, create=False):
    records = pair([HERE/"dev313.json", HERE/"dev315.json"], lock, admission, None)
    choice = choose(records)
    target = HERE/"selection.json"
    if create:
        commit(target, choice)
    require(wire(choice) == wire(read(target)), "different shortlist")
    return records, choice
