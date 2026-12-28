"""Structural verification, exact counter replay and contiguous recording assembly."""
from copy import deepcopy
import re

import oracle as o
import controls as c
import study as s
from oracle import need


def code_range(batch):
    need(type(batch) is str and re.fullmatch("[1-9][0-9]?/(1|3|9|11|33)", batch), "batch syntax")
    i, n = map(int, batch.split("/"))
    need(i <= n and len(o.CODES) % n == 0, "batch number")
    width = len(o.CODES)//n
    return o.CODES[(i-1)*width:i*width]


def expect_failure(item, admission):
    need(set(item) == {"status", "stage", "kind", "method", "seed", "turn", "reason"} and
         item["status"] == "failed" and item["stage"] in
         ("load", "interface", "generate", "oracle", "call", "answer", "counts")
         and re.fullmatch("[A-Za-z0-9 _-]{1,80}", item["reason"]), "failure shape")
    seeds = s.VISIBLE+s.SEEDS if admission else s.SEEDS
    stage, seed, turn = item["stage"], item["seed"], item["turn"]
    need(o.integer(seed) and o.integer(turn, 0, 0 if admission else s.ROUNDS) and
         (seed == 0 if stage in ("load", "interface") else seed in seeds) and
         (item["kind"] == "both" if stage in ("load", "interface", "generate")
          else item["kind"] in o.KINDS), "failure position")
    if stage in ("load", "interface", "generate", "oracle"):
        need(item["method"] == "workload" and turn == 0, "failure attribution")
    elif stage == "counts":
        need(item["method"] in s.COUNTED and
             (seed == s.VISIBLE[0] if admission else turn == s.ROUNDS), "counter failure")
    else:
        need(item["method"] in c.METHODS, "method")


def job_info(info, family, k):
    fields = {"fields", "frames", "k", "changes", "effective", "inputs", "frame_items",
              "unique_items", "unique_scores", "reads"}
    need(set(info) == fields | {"input", "output"} and
         all(re.fullmatch("[a-f0-9]{64}", info[n]) for n in ("input", "output")) and
         all(o.integer(info[n], 0) for n in fields), "job fields")
    n, f, size = info["inputs"], info["frames"], info["fields"]
    need(8 <= f <= 48 and 1024 <= n <= 24000 and max(8, k)*f <= n <= 2048*f and
         1 <= info["unique_items"] <= info["frame_items"] <= n and
         1 <= info["unique_scores"] <= info["frame_items"] and
         0 <= info["effective"] <= info["changes"] <= f*size and
         (size == 0 and not info["reads"] if family == "PLAIN" else 1 <= size <= 128)
         and info["k"] == k, "job bounds")


def admitted(frozen, registration):
    need(set(registration) == {"format", "freeze", "entries"} and
         registration["format"] == s.FORMAT and registration["freeze"] == s.fingerprint(frozen) and
         set(registration["entries"]) == set(o.CODES), "admission identity")
    seeds = s.VISIBLE + s.SEEDS
    for code, item in registration["entries"].items():
        if frozen["apps"][code] is None:
            need(item == dict(status="missing"), "missing source")
        elif item["status"] == "failed":
            expect_failure(item, True)
        else:
            family = o.FAMILY[code]
            need(item["status"] == "eligible" and set(item) == {"status", "label", "k", "jobs"}
                 and o.label(item["label"]) and set(item["jobs"]) ==
                 {f"{seed}/{kind}" for seed in seeds for kind in o.KINDS}, "eligibility")
            k = item["k"]
            need(o.integer(k, 1, 256) if family == "RANK" else o.integer(k, 0, 0), "ranking width")
            for kind in o.KINDS:
                values = set()
                for seed in seeds:
                    job = item["jobs"][f"{seed}/{kind}"]
                    job_info(job, family, k)
                    values.add(job["input"])
                need(len(values) == len(seeds), "identical streams")


def version(env):
    need(set(env) == {"python", "machine", "os", "hash_seed"} and
         env["hash_seed"] == s.HASH_SEED and env["machine"] == "arm64" and env["os"] == "Darwin"
         and re.fullmatch(r"3\.(13|15)\.[0-9]+", env["python"]), "runtime")
    return env["python"].rsplit(".", 1)[0]


def entry(code, item, prior):
    if prior["status"] != "eligible":
        need(s.wire(item) == s.wire(prior), "changed exclusion")
        return
    if item["status"] == "failed":
        expect_failure(item, False)
        return
    need(set(item) == {"status", "label", "k", "jobs"} and item["status"] == "ok" and
         item["label"] == prior["label"] and o.integer(item["k"], prior["k"], prior["k"])
         and set(item["jobs"]) == {f"{seed}/{kind}" for seed in s.SEEDS for kind in o.KINDS},
         "slot shape")
    for seed in s.SEEDS:
        for kind in o.KINDS:
            key = f"{seed}/{kind}"
            job = item["jobs"][key]
            need(set(job) == {"info", "work", "ns", "order"} and
                 s.wire(job["info"]) == s.wire(prior["jobs"][key]) and
                 job["order"] == s.schedule(code, seed, kind), "input or ordering")
            s.work_ok(job["work"], job["info"])
            ns = job["ns"]
            need(type(ns) is list and len(ns) == s.ROUNDS and
                 all(type(row) is list and len(row) == len(c.METHODS) and
                     all(o.integer(t, 1) for t in row) for row in ns), "clock data")


def record(registration, env, batch, entries):
    return dict(format=s.FORMAT, freeze=registration["freeze"], eligibility=s.fingerprint(registration),
                runtime=env, batch=batch, sequence=list(code_range(batch)), parts={}, entries=entries)


def validate(data, registration):
    need(set(data) == {"format", "freeze", "eligibility", "runtime", "batch", "sequence",
                       "parts", "entries"} and data["format"] == s.FORMAT and
         data["freeze"] == registration["freeze"] and
         data["eligibility"] == s.fingerprint(registration), "record identity")
    tag = version(data["runtime"])
    codes = code_range(data["batch"])
    need(data["sequence"] == list(codes) and set(data["entries"]) == set(codes), "record coverage")
    for code in codes:
        entry(code, data["entries"][code], registration["entries"][code])
    pieces = data["parts"]
    need(type(pieces) is dict, "partition field")
    if pieces:
        n = len(pieces)
        need(data["batch"] == "1/1" and n in (3, 9, 11, 33), "partition count")
        for i in range(n):
            batch = f"{i+1}/{n}"
            subset = {k: data["entries"][k] for k in code_range(batch)}
            expected = record(registration, data["runtime"], batch, subset)
            need(pieces[batch] == s.fingerprint(expected), "partition checksum")
    return tag


def join(files, registration):
    n = len(files)
    need(n in (3, 9, 11, 33), "expected a complete set of batches")
    entries, parts = {}, {}
    env = None
    for item in files:
        validate(item, registration)
        batch = item["batch"]
        need(not item["parts"] and batch.endswith(f"/{n}") and batch not in parts, "overlapping batches")
        need(env is None or item["runtime"] == env, "different build")
        entries.update(item["entries"])
        env = item["runtime"]
        parts[batch] = s.fingerprint(item)
    result = record(registration, env, "1/1", entries)
    result["parts"] = parts
    validate(result, registration)
    return result


def logical(entry):
    result = deepcopy(entry)
    for job in result.get("jobs", {}).values():
        job["ns"] = []
    return result


def replay(data, frozen, registration, base, accelerator):
    """One warm execution for valid streams. Repeat late failures to the original call."""
    validate(data, registration)
    for code in data["sequence"]:
        prior = registration["entries"][code]
        expected = data["entries"][code]
        if prior["status"] == "failed":
            actual = s.run(accelerator, base, code, frozen["apps"][code])
        else:
            actual = s.run(accelerator, base, code, frozen["apps"][code], registered=prior,
                           full=expected["status"] == "failed")
        need(s.wire(logical(expected)) == s.wire(actual), "replay differs for " + code)
