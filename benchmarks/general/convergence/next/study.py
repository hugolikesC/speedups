"""Source enrollment, exact workload checks and a solver independent of the start state."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
FORMAT = "finite-next-v1"
LIMIT = 3_600_000
ALL = tuple((chr(64 + n//26) if n >= 26 else "") + chr(65+n%26) for n in range(99))
CANDIDATES = ALL[19:52]
APPS = ALL[:19] + ALL[52:]
BASE = ("Direct", "Reset", "Converge", "Plain4")
TRANSFER = BASE + ("Locked", "Special")
DEVELOP = (928637,)
TEST = (745777, 590989)
VISIBLE = (1, 2)
SOURCES = ("PLAN.md", "README.md", "trial.py", "study.py", "tables.py", "native.py", "check.py",
           "bridge.c", "abi.h", "control.c", "../convergence.c")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def wire(obj):
    return json.dumps(obj, allow_nan=False, sort_keys=True, separators=(",", ":")).encode("ascii")


def digest(data):
    return sha256(data).hexdigest()


def mark(obj):
    return digest(wire(obj))


def save(path, value):
    stamp = mark(value)
    raw = wire(dict(record=value, sha256=stamp)) + b"\n"
    need(len(raw) < LIMIT, "oversized recording")
    with path.open("xb") as f:
        f.write(raw)
    print(path.name, stamp, len(raw), "bytes")


def read(path):
    raw = path.read_bytes()
    need(len(raw) < LIMIT, "oversized recording")
    obj = json.loads(raw)
    need(set(obj) == {"record", "sha256"} and raw == wire(obj)+b"\n"
         and mark(obj["record"]) == obj["sha256"], "invalid canonical record " + path.name)
    return obj["record"]


def checked(path, data):
    if path.exists():
        need(wire(data) == wire(read(path)), "existing evidence differs " + path.name)
    else:
        save(path, data)


def entries(base, name, codes, rejections):
    slots = {}
    for code in codes:
        path = base / code / name
        h = digest(path.read_bytes()) if path.is_file() else None
        status = "rejected" if code in rejections else ("missing" if h is None else "candidate")
        slots[code] = dict(sha256=h, status=status, reason=rejections.get(code, "" if h else "missing source"))
    return slots


def reasons(items):
    result = {}
    for arg in items:
        code, sep, reason = arg.partition("=")
        need(sep and code in ALL and code not in result and 1 <= len(reason) <= 240 and
             reason.isascii() and reason.isprintable() and reason.strip(), "expected distinct CODE=reason")
        result[code] = reason
    return result


def freeze(base, rejected, held=None):
    """No held source is even hashed again during selection."""
    if held is None:
        need(base.is_dir(), "held application directory")
        held = entries(base, "workload.py", APPS, rejected)
    need(set(held) == set(APPS) and any(s["sha256"] for s in held.values()),
         "no held applications or invalid assignment slots")
    kernels = entries(HERE/"kernels", "kernel.c", CANDIDATES, rejected)
    need(any(s["status"] == "candidate" for s in kernels.values()), "no eligible submissions")
    development = {code: digest((HERE.parent/code/"workload.py").read_bytes()) for code in ALL}
    return dict(format=FORMAT, common={f: digest((HERE/f).read_bytes()) for f in SOURCES},
                development=development, kernels=kernels, applications=held,
                dev_seeds=list(DEVELOP), test_seeds=list(TEST))


def frozen(base=None):
    expected = read(HERE/"sources.json")
    rejects = [f"{c}={row['reason']}" for name in ("kernels", "applications")
               for c, row in expected[name].items() if row["status"] == "rejected"]
    actual = freeze(base, reasons(rejects), expected["applications"] if base is None else None)
    need(wire(actual) == wire(expected), "changed source, enrollment or seeds")
    return expected


def methods(lock):
    return BASE + tuple(c for c in CANDIDATES if lock["kernels"][c]["status"] == "candidate")


def module(base, code, expected):
    path = base/code/"workload.py"
    raw = path.read_bytes()
    need(digest(raw) == expected, "changed workload " + code)
    spec = importlib.util.spec_from_file_location("_event_app_" + code, path)
    app = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = app
    try:
        exec(compile(raw, str(path), "exec", dont_inherit=True), app.__dict__)
    finally:
        del sys.modules[spec.name]
    return app


def sample(c, app, seed):
    data = app.cases(seed)
    need(type(data) is dict and len(data) == 1, "one case")
    label, payload = next(iter(data.items()))
    need(type(label) is str and 1 <= len(label) <= 80 and label.isascii()
         and label.isprintable(), "ASCII label")
    need(type(payload) is tuple and len(payload) == 2, "workload pair")
    table, histories = payload
    c.validate(table, histories)
    need(len(histories) >= 8 and sum(len(p) for _, p in histories) >= 32768, "small batch")
    return label, table, histories


def identity(table, histories):
    h = sha256()
    for size in (len(table), len(table[0]), len(histories)):
        h.update(size.to_bytes(2, "big"))
    for row in table:
        h.update(row)
    for start, events in histories:
        h.update(bytes([start]))
        h.update(len(events).to_bytes(4, "big"))
        h.update(events)
    return h.hexdigest()


def oracle(table, histories):
    """Compose each suffix over every incoming state before indexing by the start."""
    ident = bytes(range(256))
    maps = tuple(r.ljust(256, b"\0") for r in table)
    size = len(table[0])
    result = []
    constant = 0
    for start, events in histories:
        image = ident
        for event in reversed(events):
            image = maps[event].translate(image)
        constant += image.count(image[0], 0, size) == size
        result.append(image[start])
    return tuple(result), constant


def info(table, histories):
    answers, constant = oracle(table, histories)
    return dict(input=identity(table, histories), result=list(answers), states=len(table[0]),
                alphabet=len(table), histories=len(histories), events=sum(len(p) for _, p in histories),
                resets=sum(row.count(row[0]) == len(row) for row in table), constant=constant)


def exact(got, expected):
    need(type(got) is tuple and len(got) == len(expected)
         and all(type(v) is int for v in got) and got == expected,
         "wrong type, order, size or state")


def probes(table):
    """Exercise starts, event codes, aliases and inputs outside a generator's family."""
    size, alphabet = len(table[0]), len(table)
    yield ()
    for i in range(0, size, 128):
        yield tuple((s, b"") for s in range(i, min(i+128, size)))
    for i in range(0, alphabet, 128):
        yield tuple((e % size, bytes([e])) for e in range(i, min(i+128, alphabet)))
    rng = Random(532193)
    batch = tuple((rng.randrange(size), bytes(rng.randrange(alphabet) for _ in range(n)))
                  for n in (1, 3, 7, 15, 31, 32, 33, 128, 257, 1025))
    yield batch + batch[::-1]
    event = bytes(range(alphabet))
    stream = (event * ((65536+alphabet-1)//alphabet))[:65536]
    yield ((0, stream), (size-1, stream), (size//2, stream[::-1]), (1 % size, stream[::-1]))


class Defect(ValueError):
    """A native preflight disagreement invalidates the current freeze."""

    def __init__(self, details):
        self.details = details
        super().__init__(f"native defect {details['method']} on {details['key']}")


def native_function(c, method, chosen):
    if method == "Locked":
        method = chosen
    return getattr(c, method.lower() if method in BASE[:3] else method)


def check_native(c, lock, chosen, key, table, histories, expected):
    names = TRANSFER[:-1] if chosen else methods(lock)
    before = identity(table, histories)
    for method in names:
        got = None
        try:
            got = native_function(c, method, chosen)(c.validate(table, histories))
            exact(got, expected)
            need(identity(table, histories) == before, "mutated native input")
        except Exception as exc:
            evidence = dict(frozen=mark(lock), method=chosen if method == "Locked" else method,
                            key=key, input=before, after=identity(table, histories),
                            expected=list(expected), got=got, failure=type(exc).__name__)
            raise Defect(evidence) from exc


def application(c, lock, chosen, base, code):
    """Enforce the complete contract on fresh applications and all development inputs."""
    phase = "load"
    status = "changed input failure"
    if chosen:
        entry = lock["applications"][code]
        if entry["status"] != "candidate":
            return dict(status=entry["status"], reason=entry["reason"])
        fingerprint = entry["sha256"]
    else:
        fingerprint = lock["development"][code]
    try:
        app = module(base, code, fingerprint)
        first, jobs, seen = None, {}, set()
        for seed in (VISIBLE + TEST if chosen else DEVELOP):
            phase = f"case {seed}"
            label, table, histories = sample(c, app, seed)
            phase = f"determinism {seed}"
            need((label, table, histories) == sample(c, app, seed), phase)
            phase = f"label or table {seed}"
            need(first is None or first == (label, table), phase)
            first = label, table
            data = info(table, histories)
            phase = f"distinct streams {seed}"
            need(data["input"] not in seen, phase)
            seen.add(data["input"])
            expected = tuple(data["result"])
            check_native(c, lock, chosen, f"{code}/{seed}", table, histories, expected)
            if chosen:
                phase = f"special {seed}"
                status = "special failure"
                exact(app.special(label, table, histories), expected)
                status = "changed input failure"
            jobs[str(seed)] = data
        if chosen:
            status = "special failure"
            for i, series in enumerate(probes(table)):
                phase = f"alternate histories {i}"
                expected, _ = oracle(table, series)
                check_native(c, lock, chosen, f"{code}/probe/{i}", table, series, expected)
                exact(app.special(label, table, series), expected)
    except Defect:
        raise
    except (Exception, SystemExit) as exc:
        if not chosen:
            raise ValueError(f"required development source {code} failed at {phase}") from exc
        return dict(status=status, reason=f"{phase} ({type(exc).__name__})")
    return dict(status="eligible", label=label, jobs=jobs)


def preflight(c, lock, choice, base):
    winner = choice["chosen"] if choice else None
    slots = {code: application(c, lock, winner, base, code) for code in (APPS if choice else ALL)}
    return dict(format=FORMAT, frozen=mark(lock), choice=mark(choice) if choice else None, slots=slots)


def eligible(entry, lock, choice):
    need(set(entry) == {"format", "frozen", "choice", "slots"} and entry["format"] == FORMAT
         and entry["frozen"] == mark(lock) and entry["choice"] == (mark(choice) if choice else None),
         "eligibility identity")
    slots = entry["slots"]
    need(set(slots) == set(APPS if choice else ALL), "eligibility coverage")
    for code, row in slots.items():
        if choice:
            origin = lock["applications"][code]
            if origin["status"] != "candidate":
                need(row == dict(status=origin["status"], reason=origin["reason"]), "excluded source")
                continue
            if row["status"] in ("changed input failure", "special failure"):
                need(set(row) == {"status", "reason"} and type(row["reason"]) is str
                     and row["reason"].isascii() and row["reason"].isprintable(), "failure reason")
                continue
        need(row["status"] == "eligible" and set(row) == {"status", "label", "jobs"}
             and 1 <= len(row["label"]) <= 80 and row["label"].isascii()
             and row["label"].isprintable(), "eligible source")
        seeds = VISIBLE + TEST if choice else DEVELOP
        need(set(row["jobs"]) == set(map(str, seeds)), "checked seeds")
        seen = set()
        for job in row["jobs"].values():
            need(set(job) == {"input", "result", "states", "alphabet", "histories", "events",
                              "resets", "constant"}, "job metadata")
            need(all(type(n) is int for k, n in job.items() if k not in ("input", "result"))
                 and 1 <= job["states"] <= 256 and 1 <= job["alphabet"] <= 256
                 and 0 <= job["resets"] <= job["alphabet"] and 8 <= job["histories"] <= 128
                 and 0 <= job["constant"] <= job["histories"] and 32768 <= job["events"] <= 262144,
                 "job dimensions")
            need(type(job["result"]) is list and len(job["result"]) == job["histories"]
                 and all(type(x) is int and 0 <= x < job["states"] for x in job["result"]),
                 "ordered states")
            stamp = job["input"]
            need(type(stamp) is str and len(stamp) == 64 and stamp not in seen
                 and all(c in "0123456789abcdef" for c in stamp), "input identity")
            seen.add(stamp)
