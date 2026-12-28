"""Validate measured costs, logged choices, assignment, input evidence and chunk coverage."""
import re

import calibration as c
import experiment as x
import pinned as p
from pinned import need

PARTS = 9
BUILDS = ("3.13", "3.15")
HASH_SEED = "280173"


def manifest(package, recipes):
    need(p.stamp(package) == p.PACKAGE and p.stamp(recipes) == p.RECIPES, "different source pin")
    return dict(format=x.FORMAT, commit=p.COMMIT, parent=p.PARENT, scripts=p.scripts(),
                package=package, recipes=recipes, codes=p.CODES, profiles=c.PROFILES, train=c.TRAIN,
                held=c.HELD, guards=c.GUARDS, arms=x.ARMS, parts=PARTS, hash_seed=HASH_SEED)


def locked():
    pin = p.read(p.HERE/"sources.json")
    need(p.wire(pin) == p.wire(manifest(pin["package"], pin["recipes"])), "source lock changed")
    return pin


def codes(i):
    need(type(i) is int and 1 <= i <= PARTS, "invalid chunk")
    n = len(p.CODES)//PARTS
    return p.CODES[(i-1)*n:i*n]


def metadata(info):
    need(set(info) == {"input", "output", "size", "reply", "frames", "shape"}
         and all(re.fullmatch("[a-f0-9]{64}", info[k]) for k in ("input", "output"))
         and type(info["shape"]) is bool and type(info["frames"]) is int and 8 <= info["frames"] <= 32
         and all(type(info[k]) is int and 0 < info[k] < lim
                 for k, lim in (("size", 2**21), ("reply", 2**20))), "job metadata")


def progress(row):
    """Numbers of completed training jobs, fits and held jobs before any failure."""
    keys = {"status", "label", "train", "fit_order", "fits", "jobs"}
    if row["status"] == "ok":
        need(set(row) == keys, "slot fields")
        return 4, 2, 4
    need(row["status"] == "failed" and set(row) == keys | {"stage", "reason"}
         and re.fullmatch("[A-Za-z0-9 _-]{1,80}", row["reason"]), "slot failure")
    stage = row["stage"]
    if stage in ("load", "label", "training"):
        return 0, 0, 0
    if stage in ("fit/Tuned", "fit/Shape"):
        return 4, row["fit_order"].index(stage.split("/")[1]), 0
    match = re.fullmatch(r"held/([0-3])(?:/[0-4]/(Reference|Integrated|Tuned|Shape))?", stage)
    need(match, "failure stage")
    return 4, 2, int(match.group(1))


def entry(code, row):
    need(row["fit_order"] == x.training_order(code), "different fit order")
    n, trained, tested = progress(row)
    if row.get("stage") in ("load", "label"):
        need(row["label"] == "", "early failure")
    else:
        need(row["label"].strip() and re.fullmatch("[a-zA-Z0-9 -]{1,70}", row["label"]), "label")
    train, fits, jobs = row["train"], row["fits"], row["jobs"]
    need(type(train) is type(jobs) is list and len(train) == n and len(jobs) == tested
         and set(fits) == set(row["fit_order"][:trained]), "stage coverage")
    for info in train:
        metadata(info)
    for name, receipt in fits.items():
        c.validate(receipt, [None if name == "Tuned" else m["shape"] for m in train])
    for job, (seed, profile) in zip(jobs, x.SAMPLES):
        need(set(job) == {"info", "choices", "order", "ns"}
             and job["order"] == x.schedule(code, seed, profile), "job identity")
        metadata(job["info"])
        names = {label: c.name_for(receipt, None if label == "Tuned" else job["info"]["shape"])
                 for label, receipt in fits.items()}
        need(job["choices"] == names, "wrong predicted route")
        ns = job["ns"]
        need(type(ns) is list and len(ns) == 5 and all(
            type(line) is list and len(line) == len(x.ARMS) and all(map(c.valid_ns, line))
            for line in ns), "held durations")
    ids = [m["input"] for m in train] + [job["info"]["input"] for job in jobs]
    need(len(set(ids)) == len(ids), "reused input")


def version(env):
    need(set(env) == {"python", "os", "machine", "hash_seed"} and env["hash_seed"] == HASH_SEED
         and re.fullmatch(r"3\.(13|15)\.[0-9]+", env["python"]) and
         re.fullmatch(r"[A-Za-z0-9._-]{1,32}", env["machine"])
         and env["os"] in ("Darwin", "Linux"), "runtime settings")
    return env["python"].rsplit(".", 1)[0]


def record(pin, env, part, rows):
    block = dict(part=part, sequence=codes(part), rows=rows)
    return dict(format=x.FORMAT, freeze=p.stamp(pin), runtime=env, chunks=[block], parts=[])


def validate(data, pin):
    need(set(data) == {"format", "freeze", "runtime", "parts", "chunks"}
         and data["format"] == x.FORMAT and data["freeze"] == p.stamp(pin), "record identity")
    tag = version(data["runtime"])
    chunks = data["chunks"]
    need(type(chunks) is list and len(chunks) in (1, PARTS), "chunk count")
    parts = []
    for i, chunk in enumerate(chunks, 1):
        part, rows = chunk["part"], chunk["rows"]
        need(set(chunk) == {"part", "sequence", "rows"} and set(rows) == set(codes(part))
             and tuple(chunk["sequence"]) == codes(part), "chunk coverage")
        for code, row in rows.items():
            entry(code, row)
        if len(chunks) != 1:
            need(i == part, "chunk order")
            parts.append(p.stamp(dict(data, chunks=[chunk], parts=[])))
    need(data["parts"] == parts, "chunk checksums")
    return tag


def join(records, pin):
    need(len(records) == PARTS, "expected nine chunks")
    pieces = {}
    for rec in records:
        validate(rec, pin)
        need(len(rec["chunks"]) == 1 and rec["runtime"] == records[0]["runtime"], "mixed chunks")
        part = rec["chunks"][0]["part"]
        need(part not in pieces, "repeated chunk")
        pieces[part] = rec
    rows = [rec for _, rec in sorted(pieces.items())]
    result = dict(records[0], chunks=[r["chunks"][0] for r in rows], parts=[p.stamp(r) for r in rows])
    validate(result, pin)
    return result


def slots(data):
    return {code: chunk["rows"][code] for chunk in data["chunks"] for code in chunk["sequence"]}


def identity(row):
    return row["label"], row["train"], [job["info"] for job in row["jobs"]]
