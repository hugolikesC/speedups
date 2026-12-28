"""Admission, counter and recording schemas. No timing or application execution."""
from copy import deepcopy
import re

import trial as t
from trial import o, r, s, need

KEYS = {f"{seed}/{kind}" for seed in t.SEEDS for kind in o.KINDS}


def codes(part):
    need(o.integer(part, 1, t.PARTS), "expected chunk number 1 through 9")
    width = len(o.CODES)//t.PARTS
    return o.CODES[width*(part-1):width*part]


def failure(row, admission):
    need(set(row) == {"status", "stage", "method", "kind", "seed", "turn", "reason"}
         and row["status"] == "failed" and re.fullmatch(r"[a-zA-Z0-9 _-]{1,80}", row["reason"]),
         "failure shape")
    stage, turn, seed, method = row["stage"], row["turn"], row["seed"], row["method"]
    need(o.integer(turn, 0, t.ROUNDS) and o.integer(seed, 0)
         and (seed == 0 if stage in ("load", "interface") else seed in t.SEEDS)
         and (row["kind"] == "both" if stage in ("load", "interface", "generate")
              else row["kind"] in o.KINDS), "failure location")
    if stage in ("load", "interface", "generate", "oracle"):
        need(method == "workload" and turn == 0, "generation failure")
    elif stage == "counts":
        need(not admission and method in t.COUNTED and turn == t.ROUNDS, "work failure")
    else:
        need(not admission and stage in ("call", "answer") and method in t.METHODS, "method failure")


def admitted(frozen, data):
    need(set(data) == {"format", "freeze", "entries"} and data["format"] == t.FORMAT and
         data["freeze"] == s.fingerprint(frozen) and data["entries"].keys() == set(o.CODES),
         "admission identity")
    for code, row in data["entries"].items():
        family = o.FAMILY[code]
        if frozen["apps"][code] is None:
            need(row == {"status": "missing"}, "missing slot")
        elif row["status"] == "failed":
            failure(row, True)
        else:
            need(set(row) == {"status", "label", "k", "jobs"} and row["status"] == "eligible"
                 and o.label(row["label"]) and row["jobs"].keys() == KEYS, "admitted application")
            k = row["k"]
            need(o.integer(k, 1, 256) if family == "RANK" else o.integer(k, 0, 0), "admission k")
            for kind in o.KINDS:
                ids = set()
                for seed in t.SEEDS:
                    info = row["jobs"][f"{seed}/{kind}"]
                    r.job_info(info, family, k)
                    ids.add(info["input"])
                need(len(ids) == len(t.SEEDS), "duplicated input")
    return data


def registration(frozen):
    return admitted(frozen, s.read(t.HERE/"eligibility.json"))


def work_ok(info, work):
    need(work.keys() == set(t.COUNTED), "counted methods")
    legacy = {m: work[m].copy() for m in s.COUNTED}
    legacy["Integrated"].pop("trace", None)
    s.work_ok(legacy, info)
    for method in t.RECIPES:
        record = work[method]
        need(record.keys() == {"evaluations", "downstream", "strategies", "trace"}
             and o.integer(record["evaluations"], info["unique_items"], info["inputs"])
             and o.integer(record["downstream"], info["unique_scores"], record["evaluations"])
             and re.fullmatch(r"[0-9a-f]{64}", record["trace"]), "program telemetry")
        choices = record["strategies"]
        allowed = s.STRATEGIES if method == "Integrated" else ("direct", "reuse", "replay")
        need(type(choices) is dict and all(k in allowed and o.integer(v, 1, info["frames"])
             for k, v in choices.items()) and sum(choices.values()) == info["frames"], "frame choices")
        if method in ("Portable0", "Native0"):
            need(set(choices) == {"direct"} and record["evaluations"] == record["downstream"] ==
                 info["inputs"], "zero capacity")
        if method == "Forced":
            need("direct" not in choices, "forced reuse")


def entry(code, row, prior, timed=True):
    if prior["status"] != "eligible":
        need(s.wire(row) == s.wire(prior), "changed earlier exclusion")
        return
    if row["status"] == "failed":
        failure(row, False)
        return
    need(set(row) == {"status", "label", "k", "jobs"} and row["status"] == "ok" and
         row["label"] == prior["label"] and o.integer(row["k"], prior["k"], prior["k"])
         and row["jobs"].keys() == KEYS, "slot identity")
    for seed in t.SEEDS:
        for kind in o.KINDS:
            key = f"{seed}/{kind}"
            job = row["jobs"][key]
            need(set(job) == {"info", "work", "order", "ns"}
                 and s.wire(job["info"]) == s.wire(prior["jobs"][key])
                 and job["order"] == t.schedule(code, seed, kind), "task, reply or schedule drift")
            work_ok(job["info"], job["work"])
            n = t.ROUNDS + 1 if timed else 0
            need(type(job["ns"]) is list and len(job["ns"]) == n and
                 all(type(pass_) is list and len(pass_) == len(t.METHODS) and
                     all(o.integer(ns, 1) for ns in pass_) for pass_ in job["ns"]), "durations")


def version(env):
    need(set(env) == {"python", "machine", "os", "hash_seed"} and
         env["hash_seed"] == s.HASH_SEED and env["os"] in ("Linux", "Darwin")
         and re.fullmatch(r"[a-zA-Z0-9_.-]{1,32}", env["machine"])
         and re.fullmatch(r"3\.(13|15)\.[0-9]+", env["python"]), "runtime")
    return env["python"].rsplit(".", 1)[0]


def record(admission, runtime, part, setup, entries):
    block = dict(part=part, setup=setup, sequence=list(codes(part)), entries=entries)
    return dict(format=t.FORMAT, freeze=admission["freeze"], admission=s.fingerprint(admission),
                runtime=runtime, blocks=[block], parts=[])


def validate(data, admission):
    need(set(data) == {"format", "freeze", "admission", "runtime", "blocks", "parts"}
         and data["format"] == t.FORMAT and data["freeze"] == admission["freeze"]
         and data["admission"] == s.fingerprint(admission), "record identity")
    tag = version(data["runtime"])
    blocks = data["blocks"]
    need(type(blocks) is list and len(blocks) in (1, t.PARTS), "chunk count")
    parts = []
    for i, block in enumerate(blocks, 1):
        part, setup = block["part"], block["setup"]
        group = codes(part)
        need(set(block) == {"part", "sequence", "setup", "entries"} and
             block["sequence"] == list(group) and block["entries"].keys() == set(group),
             "chunk coverage")
        need(set(setup) == {"binary", "size", "build_ns", "config_ns"}
             and re.fullmatch(r"[0-9a-f]{64}", setup["binary"]) and o.integer(setup["size"], 1)
             and o.integer(setup["build_ns"], 1) and setup["config_ns"].keys() == set(t.RECIPES)
             and all(o.integer(ns, 1) for ns in setup["config_ns"].values()), "setup evidence")
        for code in group:
            entry(code, block["entries"][code], admission["entries"][code])
        if len(blocks) > 1:
            need(part == i, "chunk order")
            parts.append(s.fingerprint(dict(data, blocks=[block], parts=[])))
    need(data["parts"] == parts, "chunk digest")
    return tag


def join(records, admission):
    need(len(records) == t.PARTS, "supply nine chunk files")
    parts = {}
    for data in records:
        validate(data, admission)
        need(len(data["blocks"]) == 1 and data["runtime"] == records[0]["runtime"], "mixed chunks")
        part = data["blocks"][0]["part"]
        need(part not in parts, "repeated chunk")
        parts[part] = data
    result = dict(records[0], blocks=[item["blocks"][0] for _, item in sorted(parts.items())],
                  parts=[s.fingerprint(item) for _, item in sorted(parts.items())])
    validate(result, admission)
    return result


def flatten(data):
    return {code: block["entries"][code] for block in data["blocks"] for code in block["sequence"]}


def logical(row):
    logical_row = deepcopy(row)
    for job in logical_row.get("jobs", {}).values():
        del job["ns"]
    return logical_row
