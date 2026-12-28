"""Deterministic jobs, independent scalar answers, balanced orders and record checks."""
from hashlib import sha256
import json
import re
from unicodedata import normalize

VERSION = "installed-v1"
PYTHONS = ("313", "315")
HASHSEED = "762931"
ARMS = "DCPN"
SEEDS = (73, 211)
SIZES = (16, 256, 1024, 4096, 16384, 65536)
LABELS = ("CAFE\u0301   Shade", "Ｓｐａｒｅ  Part", "BÜRO  Aufsatz", "KIT   Box")
CASES = {
    f"{kind}-{mix}-{n}": (kind, mix, n)
    for kind in ("labels", "shipping") for mix in ("repeat", "unique")
    for n in (SIZES if kind == "labels" else SIZES + (262144,))
}
LOCAL = "shipping-repeat-16384"
CLOCKS = ("read", "imports", "build", "bind", "run", "total", "process")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def wire(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True,
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def mark(obj):
    return sha256(wire(obj)).hexdigest()


def identity(job):
    return sha256(repr(job).encode("utf8")).hexdigest()


def vocabulary(mix, n):
    return n if mix == "unique" else max(2, min(128, n // 16))


def values(case, seed):
    kind, mix, n = CASES[case]
    size = vocabulary(mix, n)
    ids = [seed * 1_000_000 + j % size for j in range(n)]
    state = seed + n
    for j in range(n-1, 0, -1):
        state = (1664525 * state + 1013904223) & 0xffffffff
        k = state * (j+1) >> 32
        ids[j], ids[k] = ids[k], ids[j]
    if kind == "shipping":
        return tuple(ids)
    return tuple(f"  {LABELS[i % 4]}   Ref  {i}  " for i in ids)


def encode(items):
    return ("\n".join(map(str, items)) + "\n").encode("utf8")


def expected(case, items):
    kind, mix, n = CASES[case]
    if kind == "labels":
        replies = tuple(" ".join(str.split(str.casefold(normalize("NFKC", x)))) for x in items)
        return items, replies
    # Compute the rate at every position directly from its frame and zone.
    # No mutable rates, program callbacks, lookup cache or equivalent engine.
    initial = tuple((f"zone{z}", 199 + z*40) for z in range(8))
    frames, answers = [], []
    for f in range(8):
        edits = tuple((k, v + 3*f) for z, (k, v) in enumerate(initial)
                      if f and (mix == "unique" or z == f and f % 2))
        row = items[n*f//8:n*(f+1)//8]
        frames.append((edits, row))
        reply = []
        for x in row:
            z = x % 8
            changed_at = f if mix == "unique" else z if z % 2 and z <= f else 0
            rate = 199 + 40*z + 3*changed_at
            cost = rate + 95 + 95*(x // 4000)
            reply.append(cost + cost//10 + int(cost % 10 >= 5))
        answers.append(tuple(reply))
    return (initial, tuple(frames)), tuple(answers)


def describe(seeds=SEEDS):
    cases = {}
    for name, (task, mix, n) in CASES.items():
        jobs = {}
        for seed in seeds:
            items = values(name, seed)
            need(len(items) == n and len(set(items)) == vocabulary(mix, n), "input vocabulary")
            job, reply = expected(name, items)
            jobs[str(seed)] = dict(file=sha256(encode(items)).hexdigest(),
                                   job=identity(job), reply=identity(reply))
        need(len({job["file"] for job in jobs.values()}) == len(seeds), "repeated seed")
        cases[name] = dict(task=task, mix=mix, n=n, distinct=vocabulary(mix, n), jobs=jobs)
    return cases


def shuffle(tag, elements):
    return sorted(elements, key=lambda value: mark((VERSION, tag, value)))


def square(name, seed):
    labels = shuffle(("arms", name, seed), ARMS)
    rows = ["".join(labels[(j+i) % 4] for i in (0, 1, 3, 2)) for j in range(4)]
    return shuffle(("rows", name, seed), rows)


def schedule():
    for seed in SEEDS:
        for row in range(4):
            for name in shuffle(("cases", seed, row), CASES):
                yield dict(panel="main", seed=seed, row=row, case=name, order=square(name, seed)[row])
    for seed in SEEDS:
        for row, order in enumerate(shuffle(("build", seed), ("LN", "NL"))):
            yield dict(panel="build", seed=seed, row=row, case=LOCAL, order=order)


def twice(values):
    ordered = sorted(values)
    n = len(ordered)
    return ordered[(n-1)//2] + ordered[n//2]


def modules(task, arm):
    if arm in "DC":
        return []
    if arm == "L":
        names = ["_extensions", "_native_build", "accelerator", "fastprogram"]
    elif task == "labels":
        names = ["first"] + (["_fused"] if arm == "N" else [])
    else:
        names = ["accelerator"] + (["first", "_fused"] if arm == "N" else ["_integers"])
    return ["speedups", *sorted("speedups." + n for n in names)]


def positive(v):
    return type(v) is int and 0 < v < 2**63


def observation(pin, spec, arm, obs, *, measure=True):
    case = pin["cases"][spec["case"]]
    expected_job = case["jobs"][str(spec["seed"])]
    need(set(obs) == {"arm", "modules", "heavy", "artifact", *CLOCKS, *expected_job}
         and obs["arm"] == arm, "observation fields")
    need(all(obs[k] == v for k, v in expected_job.items()), "input or answer changed")
    need(obs["modules"] == modules(case["task"], arm)
         and obs["heavy"] == (["pathlib", "typing"] if arm == "L" else []), "worker module set")
    binary = obs["artifact"]
    if arm == "L":
        need(type(binary) is dict and set(binary) == {"sha256", "size"}
             and positive(binary["size"]) and re.fullmatch("[0-9a-f]{64}", binary["sha256"]),
             "build evidence")
    else:
        need(binary is None, "unexpected build")
    incurred = {"process", "total", "run", "read"}
    if arm in "PNL":
        incurred.add("imports")
        if case["task"] == "shipping":
            incurred.add("bind")
    if arm == "L":
        incurred.add("build")
    for key in CLOCKS:
        value = obs[key]
        need(positive(value) if measure and key in incurred else type(value) is int and value == 0,
             "duration " + key)
    need(obs["total"] == sum(obs[key] for key in ("imports", "build", "bind", "run"))
         and (not measure or obs["total"] + obs["read"] < obs["process"]), "clock arithmetic")


def validate(record, pin):
    need(set(record) == {"runtime", "lock", "blocks"} and record["lock"] == mark(pin), "lock")
    env = record["runtime"]
    py = env["py"]
    need(set(env) == {"python", "py", "machine", "macos", "seed", "wheel"}
         and py in PYTHONS and env["seed"] == HASHSEED and env["machine"] == "arm64"
         and re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", env["macos"])
         and re.fullmatch(r"3\." + py[1:] + r"\.[0-9]+", env["python"])
         and env["wheel"] == pin["wheels"][py]["sha256"], "runtime")
    blocks = record["blocks"]
    need(type(blocks) is list and len(blocks) == len(pin["schedule"]), "missing blocks")
    for spec, block in zip(pin["schedule"], blocks):
        need(set(block) == {"spec", "observations"} and wire(block["spec"]) == wire(spec),
             "block or order")
        rows = block["observations"]
        need(type(rows) is list and len(rows) == len(spec["order"]), "block size")
        for arm, row in zip(spec["order"], rows):
            observation(pin, spec, arm, row)
    return py
