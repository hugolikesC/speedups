"""Freeze the 99 slots, check or measure, verify sealed evidence and replay without clocks."""

import argparse
from hashlib import sha256
from pathlib import Path
import re
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import admission as a
import bench as b
from patterns import need

FORMAT = "regex-auto-1"
APPS = HERE / "applications"
LOCK = HERE / "sources.json"
SOURCES = ("PLAN.md", "literal_first.py", "check.py", "admission.py", "bench.py", "trial.py",
           "test_trial.py", "tables.py", "../preflight.py", "../patterns.py")


def path(root, code):
    return root / code / "workload.py"


def pin(file):
    return sha256(file.read_bytes()).hexdigest() if file.is_file() else None


def sources():
    return {p: sha256((HERE/p).read_bytes()).hexdigest() for p in SOURCES}


def freeze(root):
    need(root.is_dir(), "missing enrollment root")
    pins = {code: pin(path(root, code)) for code in a.CODES}
    need(any(pins.values()), "no applications found")
    return dict(format=FORMAT, sources=sources(), apps=pins)


def seeds(lock):
    values = []
    i = 0
    while len(values) < 2:
        message = f"auto-regex/seed/{i}/".encode("ascii") + b.wire(lock)
        n = int.from_bytes(sha256(message).digest(), "big") % ((1 << 31)-1) + 1
        if n not in (1, 2) and n not in values:
            values.append(n)
        i += 1
    return values


def lockfile(codes=a.CODES):
    lock = b.read(LOCK)
    need(lock.keys() == {"format", "sources", "apps"} and lock["format"] == FORMAT
         and lock["sources"] == sources() and lock["apps"].keys() == set(a.CODES), "study files changed")
    for code in codes:
        need(pin(path(APPS, code)) == lock["apps"][code], "application drift " + code)
    return lock


def metadata(m, legacy):
    counts = ("documents", "units", "first_units", "matches", "first_matches", "groups", "flags")
    identities = ("inputs", "first_input", "answers", "pattern")
    need(m.keys() == {*counts, *identities, "starts", "shape", "kind", "changed"}
         and all(type(m[k]) is int and m[k] >= 0 for k in counts)
         and all(type(m[k]) is str and re.fullmatch("[a-f0-9]{64}", m[k]) for k in identities)
         and m["kind"] in ("str", "bytes") and type(m["changed"]) is bool
         and m["groups"] <= 6 and m["flags"] & ~a.FLAGS == 0
         and (m["starts"] is None or (type(m["starts"]) is int and m["matches"] <= m["starts"] <= 16_384)),
         "metadata")
    if legacy:
        need(m["shape"] == "Legacy" and m["flags"] == 0 and m["starts"] is not None
             and 1 <= m["documents"] <= 128 and 16_384 <= m["units"] <= 98_304
             and m["first_units"] <= m["units"] and 1 <= m["matches"] <= 2048
             and m["first_matches"] <= m["matches"], "legacy job size")
    else:
        need(m["shape"] in a.FAMILIES and 1 <= m["documents"] <= 64
             and 16_384 <= m["units"] <= 65_536 and 1024 <= m["first_units"] <= 8192
             and 1 <= m["first_matches"] <= 256 and m["first_matches"] <= m["matches"] <= 1024,
             "job size")


def evaluate(load, codes, stages, tick=None):
    rows = {}
    for code in codes:
        result = load(code)
        if type(result) is dict:
            rows[code] = result
            print("Unavailable", code, result)
            continue
        label, bundle = result
        jobs = {key: b.measure(code+"/"+key, job, stages, tick) for key, job in bundle.items()}
        rows[code] = dict(label=label, jobs=jobs)
    return rows


def run(lock, codes=a.CODES, tick=None):
    pair = seeds(lock)

    def load(code):
        return a.load(path(APPS, code), code, lock["apps"][code], pair)
    return evaluate(load, codes, b.STAGES, tick)


def verify(body, lock, *, legacy=False):
    need(body.keys() == {"manifest", "seeds", "runtime", "rows"} and body["manifest"] == b.digest(lock),
         "run identity")
    pair = lock["seeds"] if legacy else seeds(lock)
    stages = b.STAGES[1:] if legacy else b.STAGES
    need(b.wire(body["seeds"]) == b.wire(pair) and body["rows"].keys() == set(a.CODES), "run slots")
    env = body["runtime"]
    need(env.keys() == {"python", "machine", "os", "hashseed"} and env["hashseed"] == b.HASHSEED
         and all(type(v) is str and v for v in env.values())
         and re.fullmatch(r"3\.(13|15)\.\d+", env["python"]), "runtime")
    expected = {}
    keys = [f"{seed}/{kind}" for seed in pair for kind in a.KINDS]
    for code, row in body["rows"].items():
        if lock["apps"][code] is None:
            need(b.wire(row) == b.wire({"missing": True}), "missing application")
            expected[code] = row
            continue
        if "rejected" in row:
            need(row.keys() == {"rejected", "reason"}
                 and all(type(v) is str and 0 < len(v) <= 80 for v in row.values()), "rejection")
            expected[code] = row
            continue
        need(row.keys() == {"label", "jobs"} and a.label_ok(row["label"])
             and row["jobs"].keys() == set(keys), "application evidence")
        jobs = {}
        for key, job in row["jobs"].items():
            m = b.verify_job(code+"/"+key, job, stages)
            metadata(m, legacy)
            jobs[key] = {"meta": m}
        fields = ("kind", "pattern", "flags", "groups", "changed", "shape")
        need(all(len({item["meta"][k] for item in jobs.values()}) == 1 for k in fields),
             "inconsistent application pattern")
        for left, right in zip(keys[:2], keys[2:], strict=True):
            one, two = jobs[left]["meta"], jobs[right]["meta"]
            need(one["inputs"] != two["inputs"] and (legacy or one["first_input"] != two["first_input"]),
                 "duplicate seed input")
        expected[code] = dict(label=row["label"], jobs=jobs)
    return expected


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    opts = cli.add_mutually_exclusive_group(required=True)
    opts.add_argument("--freeze", action="store_true")
    opts.add_argument("--check", nargs="?", const="all", choices=("all", *a.CODES), metavar="CODE")
    opts.add_argument("--measure", action="store_true")
    opts.add_argument("--verify", nargs="+", type=Path)
    opts.add_argument("--replay", nargs="+", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--held-directory", type=Path)
    args = cli.parse_args(argv)
    if args.measure != bool(args.out) or (args.held_directory and not args.freeze):
        cli.error("use --held-directory only for enrollment and --out only for measurement")
    if args.freeze:
        lock = freeze(args.held_directory or APPS)
        b.save(LOCK, lock)
        print("Seeds", *seeds(lock))
        return
    codes = [args.check] if args.check and args.check != "all" else a.CODES
    lock = lockfile(codes)
    if args.check:
        rows = run(lock, codes)
        print("Checked", sum("jobs" in v for v in rows.values()), "of", len(codes), b.digest(rows))
        return
    if args.measure:
        need(not args.out.exists(), "choose a new output path")
        body = dict(manifest=b.digest(lock), seeds=seeds(lock), runtime=b.runtime(),
                    rows=run(lock, tick=perf_counter_ns))
        verify(body, lockfile())
        b.save(args.out, body)
        return
    actual = run(lock) if args.replay else None
    for file in args.verify or args.replay:
        body = b.read(file)
        expected = verify(body, lock)
        if actual is not None:
            changed = [k for k in codes if b.wire(actual[k]) != b.wire(expected[k])]
            need(not changed, "different replay " + ", ".join(changed))
        print("Verified", file.name, b.digest(body))


if __name__ == "__main__":
    main()
