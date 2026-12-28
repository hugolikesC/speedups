"""Inputs, expected answers, order assignment and offline record checks."""
from hashlib import sha256
import json
import re
from unicodedata import normalize

VERSION = "startup-v1"
HASHSEED = "719803"
ARMS = "DCMT"
MODES = ("source", "bytecode")
HELD = (139, 307)
TRAIN = (401, 617)
METHODS = ("reference", "configured")
LABELS = ("CAFE\u0301   Shade", "Ｓｐａｒｅ  Part", "BÜRO  Aufsatz", "KIT   Box")
CASES = {
    f"{kind}-{mix}-{n}": (kind, mix, n)
    for kind in ("labels", "cheap") for n in (16, 1024, 16384)
    for mix in ("repeat", "unique")
}
CASES["labels-repeat-65536"] = ("labels", "repeat", 65536)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def wire(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def mark(obj):
    return sha256(wire(obj)).hexdigest()


def vocabulary(mix, n):
    return n if mix == "unique" else max(2, min(128, n // 16))


def inputs(case, seed):
    kind, mix, n = CASES[case]
    size = vocabulary(mix, n)
    ids = [seed * 100000 + j % size for j in range(n)]
    # Repeatable shuffle with a specified 32-bit state transition.
    state = seed + n
    for j in range(n-1, 0, -1):
        state = (1664525 * state + 1013904223) & 0xffffffff
        k = state * (j+1) >> 32
        ids[j], ids[k] = ids[k], ids[j]
    if kind == "cheap":
        return tuple(ids)
    return tuple(f"  {LABELS[i % 4]}   Ref  {i}  " for i in ids)


def encode(items):
    return ("\n".join(map(str, items)) + "\n").encode("utf8")


def answer(case, items):
    if CASES[case][0] == "cheap":
        return tuple(1 + item for item in items)
    return tuple(" ".join(str.split(str.casefold(normalize("NFKC", item)))) for item in items)


def describe():
    jobs = {}
    for name, (kind, mix, n) in CASES.items():
        data = {}
        for seed in HELD + TRAIN:
            items = inputs(name, seed)
            raw = encode(items)
            need(len(items) == n and len(set(items)) == vocabulary(mix, n), "vocabulary")
            data[str(seed)] = dict(file=sha256(raw).hexdigest(), items=mark(items),
                                   reply=mark(answer(name, items)))
        need(len({d["items"] for d in data.values()}) == 4, "repeated seed")
        jobs[name] = dict(task=kind, count=n, distinct=vocabulary(mix, n), jobs=data)
    return jobs


def shuffle(tag, elements):
    return sorted(elements, key=lambda value: mark((VERSION, tag, value)))


def square(mode, name, seed):
    tag = (mode, name, seed)
    labels = shuffle(("arms", tag), ARMS)
    rows = ["".join(labels[(j+i) % 4] for i in (0, 1, 3, 2)) for j in range(4)]
    return shuffle(("rows", tag), rows)


def schedule():
    for mode in MODES:
        for seed in HELD:
            for row in range(4):
                for name in shuffle(("cases", mode, seed, row), CASES):
                    yield dict(mode=mode, seed=seed, row=row, case=name,
                               order=square(mode, name, seed)[row])


def twice(values):
    ordered = sorted(values)
    n = len(ordered)
    return ordered[(n-1)//2] + ordered[n//2]


def positive(v):
    return type(v) is int and 0 < v < 2**63


def chosen(log):
    """Reconstruct the pinned two-method selection rule from all training calls."""
    h, c = ([twice(row[3]) for row in log[i::2]] for i in (0, 1))
    if 100*sum(c) <= 90*sum(h) and all(100*y <= 120*x for x, y in zip(h, c)):
        return "configured"
    return "reference"


def calibration(receipt, jobs, setup):
    need(set(receipt) == {"samples", "log", "elapsed", "choice"}, "training fields")
    need(receipt["samples"] == [jobs[str(s)]["items"] for s in TRAIN], "training inputs")
    log, elapsed = receipt["log"], receipt["elapsed"]
    need(type(log) is list and len(log) == 4 and positive(elapsed), "training log length")
    for i, row in enumerate(log):
        need(type(row) is list and len(row) == 4 and type(row[0]) is int and
             row[:3] == [i//2, None, METHODS[i % 2]] and type(row[3]) is list
             and len(row[3]) == 4 and all(map(positive, row[3])), "training log values")
    need(sum(sum(row[3]) for row in log) <= elapsed < setup, "tuning clock")
    need(receipt["choice"] == chosen(log), "tuning decision")


def observation(pin, spec, arm, obs):
    jobs = pin["cases"][spec["case"]]["jobs"]
    expected = jobs[str(spec["seed"])]
    need(set(obs) == {"arm", "items", "reply", "process", "read", "imports",
                      "setup", "run", "training"} and obs["arm"] == arm, "arm")
    need(expected["items"] == obs["items"] and expected["reply"] == obs["reply"],
         "input or output identity")
    need(all(positive(obs[field]) for field in ("process", "read", "run")), "duration")
    for field, incurred in (("imports", arm in "MT"), ("setup", arm == "T")):
        value = obs[field]
        need(positive(value) if incurred else type(value) is int and value == 0,
             "unexpected " + field)
    need(sum(obs[k] for k in ("read", "imports", "setup", "run")) < obs["process"],
         "nested clock intervals")
    if arm == "T":
        calibration(obs["training"], jobs, obs["setup"])
    else:
        need(obs["training"] is None, "unexpected training")


def validate(record, pin):
    need(set(record) == {"runtime", "lock", "blocks"} and record["lock"] == mark(pin), "lock")
    env = record["runtime"]
    need(set(env) == {"python", "machine", "os", "seed"} and env["seed"] == HASHSEED and
         env["os"] in ("Darwin", "Linux") and re.fullmatch(r"[a-zA-Z0-9._-]{1,32}", env["machine"])
         and re.fullmatch(r"3\.(13|15)\.[0-9]+", env["python"]), "unsupported runtime")
    blocks = record["blocks"]
    need(type(blocks) is list and len(blocks) == len(pin["schedule"]), "missing blocks")
    for spec, block in zip(pin["schedule"], blocks):
        need(set(block) == {"spec", "observations"} and wire(block["spec"]) == wire(spec),
             "schedule drift")
        obs = block["observations"]
        need(type(obs) is list and len(obs) == len(ARMS), "missing arm")
        for arm, trial in zip(spec["order"], obs):
            observation(pin, spec, arm, trial)
    return env["python"].rsplit(".", 1)[0]
