"""Freeze, check, record and reproduce independent transfer cases for 99 programs."""

import argparse
from collections import Counter
from copy import deepcopy
import gc
from importlib import util
import json
import os
from pathlib import Path
import platform
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from evaluate import digest, durations, evaluate, need, problem

FORMAT = "outsiders-1"
PRIOR = "6cdc7fb8efd3f4807f92a9f4c89cb854f15806e6b0fde6f28d31a7be5227578c"
LETTERS = tuple((chr(64 + (i-1)//26) if i > 26 else "") + chr(65 + (i-1)%26)
                for i in range(1, 100))
HASH_SEED = "280173"
LIMIT = 4_000_000


def wire(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, allow_nan=False).encode("ascii")


def seal(body):
    return dict(record=body, sha256=digest(wire(body)))


def unseal(data):
    need(type(data) is dict and set(data) == {"record", "sha256"}
         and digest(wire(data["record"])) == data["sha256"], "checksum")
    return data["record"]


def unique(pairs):
    value = dict(pairs)
    need(len(value) == len(pairs), "duplicate JSON keys")
    return value


def read(path):
    raw = path.read_bytes()
    need(len(raw) <= LIMIT, "oversized record")
    return json.loads(raw, object_pairs_hook=unique)


def save(path, data):
    raw = wire(data) + b"\n"
    need(len(raw) <= LIMIT, "oversized record")
    with path.open("xb") as f:
        f.write(raw)


def sources():
    need(digest((HERE / "../trial.py").read_bytes()) == PRIOR, "changed original general trial")
    names = ("trial.py", "evaluate.py", "tables.py", "check.py", "PLAN.md")
    return {"../trial.py": PRIOR, **{name: digest((HERE / name).read_bytes()) for name in names}}


def paths(code, held=None, rivals=None):
    return dict(program=HERE.parent / "programs" / code / "trial.py",
                rival=(rivals or HERE.parent / "challenge") / code / "competitor.py",
                application=(held or HERE) / code / "workloads.py")


def seeds(pins):
    # Stable across machines and formatting of the manifest. No search over seeds.
    raw = wire(pins)
    result, index = [], 0
    while len(result) < 2:
        key = f"{FORMAT}/seed/{index}/".encode("ascii")
        seed = 1_000_000 + int(digest(key + raw), 16) % 9_000_000
        if seed not in result:
            result.append(seed)
        index += 1
    return result


def freeze(held=None, rivals=None):
    need(all(path is None or path.is_dir() for path in (held, rivals)), "invalid source directory")
    pins = {}
    for code in LETTERS:
        pins[code] = {role: digest(path.read_bytes()) if path.exists() else None
                      for role, path in paths(code, held, rivals).items()}
    for role in ("program", "application"):
        need(any(item[role] for item in pins.values()), "no files found for " + role)
    return seal(dict(format=FORMAT, sources=sources(), pins=pins, seeds=seeds(pins)))


def inventory(manifest):
    body = unseal(manifest)
    pins = body["pins"]
    need(set(body) == {"format", "sources", "pins", "seeds"} and body["format"] == FORMAT
         and body["sources"] == sources() and wire(body["seeds"]) == wire(seeds(pins)),
         "study lock")
    need(type(pins) is dict and set(pins) == set(LETTERS), "program inventory")
    for code in LETTERS:
        files = paths(code)
        need(type(pins[code]) is dict and set(pins[code]) == set(files), "roles")
        for role, path in files.items():
            pin = pins[code][role]
            if pin is not None:
                need(digest(path.read_bytes()) == pin, f"missing or changed {code} {role}")
    return body


def load(code, pins):
    modules, errors = {}, {}
    for role, path in paths(code).items():
        if pins[role] is None:
            errors[role] = "missing-" + role
            continue
        src = path.read_bytes()
        need(digest(src) == pins[role], f"changed {code} {role}")
        name = "_outsiders_" + role + "_" + code
        try:
            spec = util.spec_from_file_location(name, path)
            mod = util.module_from_spec(spec)
            sys.modules[name] = mod
            exec(compile(src, str(path), "exec", dont_inherit=True), mod.__dict__)
            modules[role] = mod
        except (Exception, SystemExit) as exc:
            errors[role] = problem("import-" + role, exc)
    return modules, errors


def batch(value):
    need(type(value) is str and re.fullmatch(r"[1-9][0-9]?/[1-9][0-9]?", value),
         "use --batch I/N with 1 <= I <= N <= 99")
    i, n = map(int, value.split("/"))
    need(i <= n, "batch number too large")
    return LETTERS[(i-1)*99//n:i*99//n]


def environment():
    need(not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == HASH_SEED
         and sys.implementation.name == "cpython" and gc.isenabled()
         and getattr(sys, "_is_gil_enabled", lambda: True)(),
         "use regular CPython with collection enabled and PYTHONHASHSEED=280173")
    return dict(python=platform.python_version(), os=platform.system(), machine=platform.machine(),
                hash_seed=HASH_SEED)


def check_runtime(env):
    need(type(env) is dict and set(env) == {"python", "os", "machine", "hash_seed"}
         and env["hash_seed"] == HASH_SEED and re.fullmatch(r"3\.(13|15)\.\d+", env["python"])
         and all(type(v) is str and re.fullmatch("[A-Za-z0-9_.-]+", v) for v in env.values()),
         "expected CPython 3.13 or 3.15")


def findings(program):
    problems = set(program["issues"])
    for key, row in program["jobs"].items():
        if "error" in row:
            problems.add(key + "=" + row["error"])
        else:
            for method, status in row["status"].items():
                if status not in ("ok", "missing-rival"):
                    problems.add(f"{key}/{method}={status}")
    return sorted(problems)


def collect(manifest, group, timed):
    lock = inventory(manifest)
    env = environment() if timed else None
    if timed:
        check_runtime(env)
    codes, programs = batch(group), {}
    issues = 0
    for code in codes:
        mods, errors = load(code, lock["pins"][code])
        item = evaluate(code, mods, errors, lock["seeds"], "measure" if timed else "check")
        programs[code] = item
        flags = findings(item)
        issues += int(any(f != "missing-rival" for f in flags))
        print(code, ", ".join(flags) if flags else "ok", file=sys.stderr, flush=True)
    inventory(manifest)
    result = seal(dict(format=FORMAT, manifest=manifest["sha256"], seeds=lock["seeds"],
                       runtime=env, batch=group, sequence=list(codes), programs=programs))
    print(len(codes), "targets,", issues, "with findings beyond an absent rival")
    return result, issues


def check_one(code, item, lock, replay):
    other = deepcopy(item)
    late = False
    for row in other["jobs"].values():
        if "error" not in row:
            durations(row)
            del row["ns"]
            late |= any("@" in s and not s.endswith("@0") for s in row["status"].values())
    modules, errors = load(code, lock["pins"][code])
    action = "replay" if replay or late else "check"
    expected = evaluate(code, modules, errors, lock["seeds"], action)
    need(wire(expected) == wire(other), "irreproducible evidence for " + code)


def verify(data, manifest, replay=False, lock=None):
    lock = inventory(manifest) if lock is None else lock
    body = unseal(data)
    need(set(body) == {"format", "manifest", "seeds", "runtime", "batch", "sequence", "programs"}
         and body["format"] == FORMAT and body["manifest"] == manifest["sha256"]
         and wire(body["seeds"]) == wire(lock["seeds"]), "study header")
    check_runtime(body["runtime"])
    codes = batch(body["batch"])
    need(type(body["programs"]) is dict and set(body["programs"]) == set(codes)
         and body["sequence"] == list(codes), "record coverage")
    for code in codes:
        check_one(code, body["programs"][code], lock, replay)
    return body


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    for flag in ("freeze", "check", "measure"):
        mode.add_argument("--" + flag, action="store_true")
    for flag in ("verify", "replay"):
        mode.add_argument("--" + flag, type=Path, metavar="FILE", nargs="+")
    parser.add_argument("--manifest", type=Path, default=HERE / "sources.json")
    parser.add_argument("--held-directory", type=Path, help="hash-only root containing LETTER/workloads.py")
    parser.add_argument("--rival-directory", type=Path, help="hash-only root containing LETTER/competitor.py")
    parser.add_argument("--batch", help="contiguous part I/N, defaults to 1/1")
    parser.add_argument("--out", type=Path, metavar="NEW.json")
    args = parser.parse_args()
    if not __debug__ or bool(args.out) != args.measure:
        parser.error("enable checks, use --out exactly for --measure")
    if not args.freeze and (args.held_directory or args.rival_directory):
        parser.error("source overrides apply only to --freeze")
    if args.batch and not (args.check or args.measure):
        parser.error("--batch requires --check or --measure")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        parser.error("choose a new output in an existing directory")
    try:
        if args.freeze:
            data = freeze(args.held_directory, args.rival_directory)
            save(args.manifest, data)
            body = unseal(data)
            missing = Counter(role for row in body["pins"].values() for role, v in row.items() if v is None)
            print(data["sha256"], "seeds", *body["seeds"], "missing", dict(missing))
            return
        manifest = read(args.manifest)
        if args.measure or args.check:
            result, count = collect(manifest, args.batch or "1/1", args.measure)
            need(wire(read(args.manifest)) == wire(manifest), "changed manifest")
            if args.measure:
                verify(result, manifest)
                save(args.out, result)
                print(result["sha256"])
            elif count:
                raise SystemExit(1)
            return
        lock = inventory(manifest)
        for path in args.verify or args.replay:
            body = verify(read(path), manifest, bool(args.replay), lock)
            print(path.name, len(body["sequence"]), "targets verified")
    except (ValueError, TypeError, KeyError, IndexError, OSError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
