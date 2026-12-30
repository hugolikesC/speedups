"""Deterministic labeled TSV workloads and one separate earlier counterexample."""

import json
from pathlib import Path
import random
import runpy

HERE = Path(__file__).resolve().parent
Z = HERE.parent / "ties" / "cases" / "confirmation" / "Z.py"
COUNT = 32768
PROFILES = (
    ("DA", "unique", "random", None),
    ("DB", "pairs", "random", None),
    ("DC", "few", "ascending", 20),
    ("DD", "sparse", "random", 64),
    ("DE", "unique", "descending", 10),
    ("DF", "skew", "random", None),
    ("DG", "single", "random", None),
    ("DH", "few", "random", 500),
    ("DI", "sparse", "ascending", 200),
    ("DJ", "skew", "descending", None),
    ("DK", "few", "random", 1),
    ("DL", "pairs", "random", 25),
    ("DM", "single", "random", 20),
    ("DN", "unique", "random", None),
    ("DO", "skew", "random", 100),
)


def jobs():
    for index, (code, density, order, limit) in enumerate(PROFILES):
        spec = json.loads((HERE / "inputs" / f"{code}.json").read_bytes())
        yield dict(code=code, title=spec["title"], kind="labels", density=density,
                   order=order, limit=limit, count=COUNT, seed=492000 + index)
    for k in (409, 512, 513):
        yield dict(code=f"Z{k}", title=f"Room staffing, first {k} talks", kind="rooms",
                   density="eight", order="random", limit=k, count=4096, seed=604526)


def integers(n, shape):
    if shape == "unique":
        return [i - n // 2 for i in range(n)]
    if shape == "pairs":
        return [i // 2 - n // 4 for i in range(n)]
    if shape == "few":
        return [i % 64 - 32 for i in range(n)]
    if shape == "single":
        return [-1] * n
    if shape == "skew":
        return [0 if i % 4 else i // 4 - n // 8 for i in range(n)]
    if shape == "sparse":
        return [i - n // 2 - (i % 16 == 1) for i in range(n)]
    raise ValueError(shape)


def make(job):
    if job["kind"] == "rooms":
        rows = runpy.run_path(str(Z))["make"](job["count"], job["seed"])
        return b"".join(("\t".join(row) + "\n").encode() for row in rows)
    spec = json.loads((HERE / "inputs" / (job["code"] + ".json")).read_bytes())
    rng = random.Random(job["seed"])
    keys = integers(job["count"], job["density"])
    if job["order"] == "random":
        rng.shuffle(keys)
    else:
        keys.sort(reverse=job["order"] == "descending")
    lines = []
    for i, key in enumerate(keys):
        value = [rng.choice(spec["labels"]), rng.choice(spec["details"])]
        field = json.dumps(value, ensure_ascii=(i % 3 == 0), separators=(",", ":"))
        lines.append(f"{key}\t{field}\trow-{i:05d}\n".encode())
    return b"".join(lines)


def room_answer(data, limit):
    records = []
    for line in data.splitlines(keepends=True):
        room, _, ticket = line.split(b"\t")
        counts = json.loads(ticket)
        records.append((room, -(counts["confirmed"] + counts["waitlist"]), line))
    records.sort(key=lambda item: item[:2])
    return b"".join(line for _, _, line in records[:limit])
