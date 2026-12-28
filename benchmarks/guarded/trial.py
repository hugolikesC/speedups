"""Guarded marker search, two independent clock boundaries and offline replay."""

import argparse
from hashlib import sha256
import gc
import json
import os
from pathlib import Path
import platform
import re
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT), str(HERE.parent / "paths")]
from speedups import guarded
import fixtures
import jobs
from patterns import METHODS, STAGES, LINK, build, collect, inspect, need, stamp

FORMAT = "guard-study-1"
HASH_SEED = "280173"
LOCK = HERE / "sources.json"
APPS = HERE / "applications"
FILES = ("PLAN.md", "trial.py", "jobs.py", "preflight.py", "patterns.py", "check.py", "tables.py",
         "../paths/fixtures.py", "../paths/controls.py", "../../speedups/guarded.py")
PARTS = ("history", "1", "2", "3")
LIMIT = 3_800_000


def wire(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(x):
    return sha256(wire(x)).hexdigest()


def read(path):
    raw = path.read_bytes()
    need(len(raw) < LIMIT, "record size")
    obj = json.loads(raw)
    need(obj.keys() == {"record", "sha256"} and raw == wire(obj)+b"\n" and
         digest(obj["record"]) == obj["sha256"], "record encoding or checksum")
    return obj["record"]


def save(path, record):
    data = wire(dict(record=record, sha256=digest(record))) + b"\n"
    need(len(data) < LIMIT, "record size")
    with path.open("xb") as out:
        out.write(data)
    print(path.name, digest(record), len(data), "bytes")


def sources():
    need(Path(guarded.__file__).resolve() == (ROOT / "speedups/guarded.py").resolve(),
         "use the local guarded module")
    return {k: sha256((HERE / k).read_bytes()).hexdigest() for k in FILES}


def application_path(root, code):
    return root / code / "workload.py"


def pin(path):
    return sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def freeze(root):
    need(root.is_dir(), "expected a folder of application slots")
    pins = {code: pin(application_path(root, code)) for code in jobs.CODES}
    need(any(pins.values()), "no applications")
    return dict(format=FORMAT, sources=sources(), applications=pins)


def seeds(lock):
    pair = []
    i = 0
    while len(pair) < 2:
        key = f"guarded/streams/{i}/".encode("ascii") + wire(lock)
        n = int.from_bytes(sha256(key).digest(), "big") % ((1 << 31)-1) + 1
        if n not in (1, 2) and n not in pair:
            pair.append(n)
        i += 1
    return pair


def sha(x):
    return type(x) is str and re.fullmatch("[a-f0-9]{64}", x)


def lockfile():
    lock = read(LOCK)
    need(lock.keys() == {"format", "sources", "applications"} and lock["format"] == FORMAT
         and lock["sources"] == sources() and lock["applications"].keys() == set(jobs.CODES)
         and all(x is None or sha(x) for x in lock["applications"].values()), "source manifest")
    return lock


def portion(batch):
    if batch == "all":
        return tuple(fixtures.HISTORY), jobs.CODES
    if batch == "history":
        return tuple(fixtures.HISTORY), ()
    need(batch in PARTS[1:], "batch")
    end = 33 * int(batch)
    return (), jobs.CODES[end-33:end]


def check_paths(lock, codes):
    for code in codes:
        need(pin(application_path(APPS, code)) == lock["applications"][code], "source drift " + code)


def schedule(label, stage):
    def permutation(salt):
        return sorted(METHODS, key=lambda m: digest([label, stage, salt, m]))
    rows = [permutation("warmup")]
    for block in (1, 2):
        names = permutation(block)
        for offset in range(4):
            rows.append([names[(offset+i) % 4] for i in (0, 1, 3, 2)])
    return rows


def once(job, method, stage, tick):
    if tick is not None:
        re.purge()
    if stage == "compiled":
        scan = build(method, job.spec, guarded.compile_guarded)
    if tick is not None:
        gc.collect(0)
        start = tick()
    if stage == "cold":
        scan = build(method, job.spec, guarded.compile_guarded)
    held = collect(scan, job.docs)
    if stage == "cold":
        del scan
    if tick is not None:
        elapsed = tick()-start
        need(type(elapsed) is int and elapsed > 0, "clock resolution")
    inspect(held, job.docs, job.expected)
    del held
    return elapsed if tick is not None else None


def run_job(label, job, tick):
    row = {"meta": job.info}
    for stage in STAGES:
        if tick is not None:
            gc.collect()
        orders = schedule(label, stage)
        rounds = []
        for order in (orders if tick is not None else orders[:1]):
            values = []
            for method in order:
                try:
                    values.append([method, once(job, method, stage, tick)])
                except Exception as exc:
                    raise ValueError(f"{label} {stage} {method} pass {len(rounds)}") from exc
            rounds.append(values)
        if tick is not None:
            row[stage] = rounds
    return row


def run(repo, lock, batch, tick=None):
    names, codes = portion(batch)
    check_paths(lock, codes)
    history, apps = {}, {}
    chosen = seeds(lock)
    for name in names:
        history[name] = run_job("history/"+name, jobs.history(name, repo), tick)
    for code in codes:
        source = lock["applications"][code]
        if source is None:
            apps[code] = {"missing": True}
            continue
        result = jobs.load_app(code, application_path(APPS, code), source, chosen)
        if type(result) is dict:
            apps[code] = result
            continue
        label, bundle = result
        rows = {k: run_job(code+"/"+k, item, tick) for k, item in bundle.items()}
        apps[code] = dict(label=label, jobs=rows)
    check_paths(lock, codes)
    return dict(history=history, applications=apps)


def runtime():
    need(sys.implementation.name == "cpython" and sys.version_info[:2] in ((3, 13), (3, 15))
         and not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == HASH_SEED
         and sys.dont_write_bytecode and sys.flags.no_site and gc.isenabled()
         and getattr(sys, "_is_gil_enabled", lambda: True)(),
         "use regular GIL CPython 3.13 or 3.15 with PYTHONHASHSEED=280173 and -B -S")
    return dict(python=platform.python_version(), arch=platform.machine(),
                os=platform.system(), hashseed=HASH_SEED)


def check_job(label, row, historical=None):
    need(row.keys() == {"meta", *STAGES}, "job fields")
    m = row["meta"]
    nums = ("documents", "units", "positions", "blocked", "matches", "captures")
    ids = ("pattern", "inputs", "answers")
    need(m.keys() == {"kind", *nums, *ids} and all(sha(m[k]) for k in ids)
         and m["kind"] in ("bytes", "str") and all(type(m[k]) is int and m[k] >= 0 for k in nums)
         and 1 <= m["matches"] <= m["positions"] - m["blocked"] and m["captures"] <= 6,
         "job shape")
    if historical is None:
        need(1 <= m["documents"] <= 128 and 16_384 <= m["units"] <= 98_304
             and m["matches"] <= 2048 and m["positions"] <= 16_384, "application bounds")
    else:
        _, _, pages, links, _ = fixtures.HISTORY[historical]
        need(m["documents"] == pages and m["matches"] >= links and m["captures"] == 1
             and m["pattern"] == stamp(LINK) and m["kind"] == "str", "historical bounds")
    for stage in STAGES:
        for actual, order in zip(row[stage], schedule(label, stage), strict=True):
            for pair, name in zip(actual, order, strict=True):
                need(type(pair) is list and len(pair) == 2 and pair[0] == name
                     and type(pair[1]) is int and pair[1] > 0, "order or duration")
    return {"meta": m}


def verify(body, lock):
    need(body.keys() == {"format", "manifest", "batch", "seeds", "runtime", "history", "applications"}
         and body["format"] == FORMAT and body["manifest"] == digest(lock)
         and wire(body["seeds"]) == wire(seeds(lock)), "study identity")
    env = body["runtime"]
    need(env.keys() == {"python", "arch", "os", "hashseed"}
         and all(type(v) is str and v for v in env.values())
         and re.fullmatch(r"3\.(13|15)\.[0-9]+", env["python"]) and env["hashseed"] == HASH_SEED,
         "runtime")
    names, codes = portion(body["batch"])
    check_paths(lock, codes)
    need(body["history"].keys() == set(names) and body["applications"].keys() == set(codes), "slots")
    history = {name: check_job("history/"+name, body["history"][name], name) for name in names}
    apps = {}
    keys = [f"{s}/{kind}" for s in body["seeds"] for kind in jobs.KINDS]
    for code in codes:
        item = body["applications"][code]
        if lock["applications"][code] is None:
            need(wire(item) == wire({"missing": True}), "missing application")
            apps[code] = item
        elif "rejected" in item:
            need(item.keys() == {"rejected", "reason"} and all(type(s) is str and 0<len(s)<=80
                 for s in item.values()), "rejection reason")
            apps[code] = item
        else:
            need(item.keys() == {"label", "jobs"} and jobs.pattern_label(item["label"])
                 and item["jobs"].keys() == set(keys), "application keys")
            rows = {k: check_job(code+"/"+k, item["jobs"][k]) for k in keys}
            need(len({j["meta"]["pattern"] for j in rows.values()}) == 1 and
                 all(rows[k]["meta"]["inputs"] != rows[l]["meta"]["inputs"]
                     for k, l in zip(keys[:2], keys[2:])), "pattern or seed drift")
            apps[code] = dict(label=item["label"], jobs=rows)
    return dict(history=history, applications=apps)


def record(lock, batch, env, data):
    return dict(format=FORMAT, manifest=digest(lock), batch=batch, runtime=env,
                seeds=seeds(lock), **data)


def combine(lock, parts):
    need(sorted(x["batch"] for x in parts) == sorted(PARTS), "all four distinct batches required")
    env = parts[0]["runtime"]
    data = dict(history={}, applications={})
    for body in parts:
        verify(body, lock)
        need(body["runtime"] == env, "different runtimes")
        for k in data:
            data[k].update(body[k])
    return record(lock, "all", env, data)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "check", "measure"):
        mode.add_argument("--"+name, action="store_true")
    for name in ("verify", "replay", "combine"):
        mode.add_argument("--"+name, type=Path, nargs="+")
    cli.add_argument("--batch", choices=PARTS)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--repo", type=Path, default=ROOT)
    cli.add_argument("--held-directory", type=Path)
    args = cli.parse_args(argv)
    if ((args.measure or bool(args.combine)) != bool(args.out)
        or (args.held_directory and not args.freeze)
        or (args.batch and not (args.measure or args.check))):
        cli.error("use --out for measure/combine, --held-directory for freeze, --batch for check/measure")
    if args.out:
        need(not args.out.exists(), "choose a new output")
    if args.freeze:
        body = freeze(args.held_directory or APPS)
        save(LOCK, body)
        print("Seeds", *seeds(body))
        return
    lock = lockfile()
    batch = args.batch or "all"
    if args.verify or args.replay:
        cache = {}
        for path in args.verify or args.replay:
            body = read(path)
            expected = verify(body, lock)
            if args.replay:
                b = body["batch"]
                if b not in cache:
                    cache[b] = run(args.repo, lock, b)
                need(wire(expected) == wire(cache[b]), "replay drift")
            print("Verified", path.name, digest(body))
        return
    if args.combine:
        body = combine(lock, [read(p) for p in args.combine])
    else:
        env = runtime() if args.measure else None
        data = run(args.repo, lock, batch, perf_counter_ns if args.measure else None)
        for name, item in data["applications"].items():
            if "jobs" not in item:
                print("Unavailable", name, item)
        if args.check:
            print("Checked", batch, digest(data))
            return
        body = record(lock, batch, env, data)
    verify(body, lockfile())
    save(args.out, body)


if __name__ == "__main__":
    main()
