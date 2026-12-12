"""Shared protocol for testing a fixed choice on unseen streams."""
from __future__ import annotations

import argparse
from collections import Counter
import gc
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
from functools import lru_cache
from random import Random
import re
from statistics import median
import sys

CANDIDATES = "ABCDEF"
DEV = "IJKLM"
TEST = "NOPQRS"
HASH_SEED = "280173"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def wire(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def fingerprint(obj):
    return digest(wire(obj))


def distinct(pairs):
    result = dict(pairs)
    need(len(result) == len(pairs), "duplicate JSON key")
    return result


def read(path):
    return json.loads(Path(path).read_bytes(), object_pairs_hook=distinct)


def save(path, obj):
    with Path(path).open("xb") as f:
        f.write(wire(obj) + b"\n")


@lru_cache(maxsize=None)
def module(folder, file):
    path = folder / file
    name = "_trial_" + folder.name.replace("-", "_") + "_" + file.replace("/", "_")[:-3]
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def families(stage):
    need(stage in ("development", "test"), "unknown split")
    return DEV if stage == "development" else TEST


def pins(study, stage=None):
    names = ["../sequence_trials.py", "compare.py", "PLAN.md", "direct.py", "G/audit.py", "H/audit.py"]
    names += [letter + "/candidate.py" for letter in CANDIDATES]
    if stage is not None:
        names += [letter + "/workload.py" for letter in families(stage)]
    return {p: digest((study.HERE / p).read_bytes()) for p in names}


def factories(study):
    return {**study.DIRECT,
            **{p: module(study.HERE, p + "/candidate.py").make for p in CANDIDATES}}


def orderings(study, key):
    labels = list(study.DIRECT) + list(CANDIDATES)
    rng = Random(int(digest(key.encode("ascii"))[:16], 16))
    rows = [labels]
    for _ in range(study.BLOCKS):
        block = [[labels[(i + d) % 8] for d in (0, 1, 7, 2, 6, 3, 5, 4)] for i in range(8)]
        rng.shuffle(block)
        rows.extend(block)
    pairs = Counter(pair for row in rows[1:] for pair in zip(row, row[1:]))
    need(len(pairs) == 56 and set(pairs.values()) == {study.BLOCKS}, "unbalanced neighbors")
    for column in zip(*rows[1:]):
        need(Counter(column) == {p: study.BLOCKS for p in labels}, "unbalanced positions")
    return rows


def streams(study, stage):
    for group in families(stage):
        generate = module(study.HERE, group + "/workload.py").cases
        for seed in study.SEEDS[stage]:
            items = generate(seed)
            need(type(items) is dict and len(items) == 2, group)
            for name in sorted(items):
                need(re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", name), name)
                yield f"{group}/{name}/{seed}", items[name]


def statistics(study, record):
    labels = list(study.DIRECT) + list(CANDIDATES)
    return {k: {p: median(r["ns"][p] for r in item["rounds"][1:]) for p in labels}
            for k, item in record["cases"].items()}


def choice(study, development):
    need(development["stage"] == "development" and development["python"].startswith("3.13.")
         and development["implementation"] == "CPython", "choice must use development on CPython 3.13")
    costs = statistics(study, development)
    totals = {p: sum(row[p] for row in costs.values()) for p in CANDIDATES}
    return dict(selected=min(CANDIDATES, key=lambda p: (totals[p], p)),
                development_sha256=development["sha256"], sums_ns=totals)


def locked(study):
    result = read(study.HERE / "choice.json")
    data = read(study.HERE / "development.json")
    check_header(study, data, "development")
    need(result == choice(study, data), "selection mismatch")
    return result


def check_header(study, data, stage):
    need(data["stage"] == stage and data["seeds"] == list(study.SEEDS[stage]), "study phase")
    need(data["sources"] == pins(study, stage) and pins(study) == read(study.HERE / "sources.json"),
         "program digests")
    need(data["sha256"] == fingerprint({k: v for k, v in data.items() if k != "sha256"}),
         "record digest")
    need(data["choice"] == (None if stage == "development" else locked(study)), "fixed choice")
    need(data["hash_seed"] == HASH_SEED, "hash seed")
    for key in ("system", "machine", "python", "implementation"):
        need(type(data[key]) is str and data[key], "environment")
    names = list(data["cases"])
    for family in families(stage):
        for seed in study.SEEDS[stage]:
            need(sum(k.startswith(family + "/") and k.endswith("/" + str(seed))
                     for k in names) == 2, (family, seed))
    need(len(names) == 2 * len(families(stage)) * len(study.SEEDS[stage]), "case count")


def check_case(study, key, record, info):
    need(wire(record["info"]) == wire(info), (key, "evidence"))
    for row, order in zip(record["rounds"], orderings(study, key), strict=True):
        need(row["order"] == order and set(row["ns"]) == set(order), (key, "trial order"))
        need(all(type(n) is int and n > 0 for n in row["ns"].values()), (key, "trial time"))
        need(row["checked"] == info["output_sha256"], (key, "answers"))


def verify(study, data):
    stage = data["stage"]
    check_header(study, data, stage)
    builds = factories(study)
    for key, sample in streams(study, stage):
        info, _ = study.prepare(sample, builds)
        check_case(study, key, data["cases"][key], info)
    return data


def collect(study, stage, repeat):
    need(pins(study) == read(study.HERE / "sources.json"), "different programs")
    if repeat:
        need(os.environ.get("PYTHONHASHSEED") == HASH_SEED and not sys.flags.ignore_environment,
             "set PYTHONHASHSEED=280173 and enable environment variables")
    builds = factories(study)
    record = dict(stage=stage, seeds=list(study.SEEDS[stage]), sources=pins(study, stage),
                  python=platform.python_version(), implementation=platform.python_implementation(),
                  machine=platform.machine(), system=platform.system(), hash_seed=HASH_SEED,
                  choice=None if stage == "development" else locked(study), cases={})
    for key, sample in streams(study, stage):
        print(stage, key, file=sys.stderr, flush=True)
        info, expected = study.prepare(sample, builds)
        rounds = []
        gc.collect()
        orders = orderings(study, key)
        for order in orders if repeat else orders[:1]:
            ns = {}
            for plan in order:
                gc.collect(0)
                elapsed, outputs = study.timed(builds[plan], sample)
                study.compare(outputs, expected, (key, plan))
                need(study.signature(sample) == info["input_sha256"], (key, plan, "mutated input"))
                del outputs
                ns[plan] = elapsed
            rounds.append(dict(order=order, ns=ns, checked=info["output_sha256"]))
        observed = dict(info=info, rounds=rounds)
        if repeat:
            check_case(study, key, observed, info)
        record["cases"][key] = observed
    record["sha256"] = fingerprint(record)
    check_header(study, record, stage)
    return record


def main(study):
    parser = argparse.ArgumentParser(description=study.__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--freeze", action="store_true", help="print algorithm digests")
    action.add_argument("--audit", action="store_true", help="independent tests, no study cases")
    action.add_argument("--measure", choices=("development", "test"))
    action.add_argument("--replay", choices=("development", "test"), help="one pass per method")
    action.add_argument("--choose", type=Path, help="a development recording")
    action.add_argument("--verify", type=Path, help="check saved measurements offline")
    parser.add_argument("--out", type=Path, help="new output path")
    args = parser.parse_args()
    if args.freeze:
        print(json.dumps(pins(study), sort_keys=True, indent=2))
    elif args.audit:
        exercise = module(study.HERE, "G/audit.py").exercise
        for name, make in factories(study).items():
            print("Checking", name, flush=True)
            exercise(make)
    elif args.verify:
        verify(study, read(args.verify))
        print("Checked sources, inputs, evidence, orders, clocks and selection.")
    elif args.replay:
        collect(study, args.replay, False)
        print("All methods matched every reference answer.")
    else:
        if not args.out or args.out.exists():
            parser.error("provide a new --out file")
        if args.choose:
            output = choice(study, verify(study, read(args.choose)))
            print(output["selected"])
        else:
            output = collect(study, args.measure, True)
        save(args.out, output)
