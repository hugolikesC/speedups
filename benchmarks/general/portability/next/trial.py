"""Eight fixed complete-call methods on the old panel or fresh applications."""
import argparse
from collections import Counter
import gc
from hashlib import sha256
from importlib import util
import os
from pathlib import Path
import re
import sys
import sysconfig
from time import perf_counter_ns as tick

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from evidence import METHODS, additions, prepare

SCHEMA = "portability-next-v1"
FRESH_SEEDS = (80729981, 632945381)
PINS = ("trial.py", "evidence.py", "bulk.py", "native.c", "build.py",
        "PLAN.md", "BOUNDS.md", "check.py", "tables.py")
PARENT = {
    "trial.py": "a0dbc492cc7eea90e5eb84a4d132c743b13cb0a15ce99f44bd352e197d70ede5",
    "PLAN.md": "1e6a1c324a52b4814c0b05a2c11923640c70f6bd6669dce679bcc0984ed29b0b",
    "sources.json": "cc904bcd866cd2f2b6fcd5b7ba44834318ed00ca72bdac119a8dd58810dbaea2",
}


def load(path, name):
    spec = util.spec_from_file_location(name, path)
    module = util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def prior(directory=HERE.parent):
    for name, expected in PARENT.items():
        if sha256((directory / name).read_bytes()).hexdigest() != expected:
            raise ValueError("changed parent " + name)
    return load(directory / "trial.py", "_portability")


def binary(path):
    if (sys.implementation.name != "cpython" or sysconfig.get_config_var("Py_GIL_DISABLED")
            or not path or not path.is_file()
            or path.name != "_portbulk" + sysconfig.get_config_var("EXT_SUFFIX")):
        raise ValueError("supply the trusted compiled _portbulk extension with --native")
    return load(path.resolve(), "_portbulk")


def sources(p):
    return dict(parent=p.sources(), prior=PARENT,
                current={name: p.digest((HERE / name).read_bytes()) for name in PINS})


def freeze(p, panel, directory, reject):
    if panel == "original":
        p.need(not reject, "no changes to old panel")
        source = p.read(p.HERE / "sources.json")
        p.enrollment(source)
        seeds = p.SEEDS
    else:
        p.need(directory.is_dir(), "missing application directory")
        source = p.freeze(directory, reject)
        seeds = FRESH_SEEDS
    return p.seal(dict(schema=SCHEMA, panel=panel, seeds=list(seeds), sources=sources(p),
                       entries=p.unseal(source)["entries"]))


def enrolled(p, panel, directory, frozen):
    entries = p.unseal(frozen)["entries"]
    reject = [c + "=" + item["reason"] for c, item in entries.items()
              if item["status"] == "rejected"]
    p.need(p.wire(freeze(p, panel, directory, reject)) == p.wire(frozen), "source or slot drift")
    codes = [c for c in p.LETTERS if entries[c]["status"] == "included"]
    p.need(codes, "no included applications")
    return codes


def orders(key):
    def shuffle(group, values):
        return sorted(values, key=lambda x: sha256(f"{key}/{group}/{x}".encode()).digest())
    rows = [shuffle("warm", METHODS)]
    for i in shuffle("start", range(8)):
        rows.append([METHODS[(i + j) % 8] for j in (0, 1, 7, 2, 6, 3, 5, 4)])
    return rows


def exercise(p, key, kind, methods, payload, target, timed):
    n = len(payload[int(kind == "FIND")])
    schedule = orders(key)
    scores, warm = {m: [] for m in METHODS}, {}
    for i, order in enumerate(schedule if timed else [METHODS]):
        for name in order:
            run = methods[name]
            rows, requests = p.fresh(payload)
            if timed:
                gc.collect(0)
                start = tick()
                answer = run(rows, requests)
                ns = tick() - start
                p.need(ns > 0, "nonpositive clock")
                if i:
                    scores[name].append(ns)
                else:
                    warm[name] = ns
            else:
                answer = run(rows, requests)
            p.need(p.stamp(kind, answer, n) == target, key + " wrong " + name)
            del rows, requests, answer
    return dict(order=schedule, ns=scores, warmup_ns=warm) if timed else {}


def must_miss(p, panel, code, profile):
    return panel == "original" or profile == "adverse" or (p.LETTERS.index(code) + 1) % 4 != 0


def program(p, directory, manifest, code, factory, native, timed):
    kind, panel = p.FAMILY[code], manifest["panel"]
    folder = p.HERE if panel == "original" else directory
    rel = os.path.relpath(folder / code / "workload.py", p.HERE)
    mod = p.load(rel, manifest["entries"][code]["sha256"])
    if native is not None:
        fn = mod.compute if kind == "READ" else mod.project
        methods = p.methods(kind, mod, factory)
        methods.update(additions(kind, fn, native))
    seen, rows = {}, {}
    for seed in manifest["seeds"]:
        samples = mod.cases(seed)
        p.need(type(samples) is dict and tuple(samples) == p.KINDS, "ordinary then adverse")
        width = None
        for label, payload in samples.items():
            key = f"{code}/{label}/{seed}"
            info, target = prepare(p, kind, mod, factory, payload,
                                   must_miss(p, panel, code, label), native)
            p.need(info["input"] != seen.get(label), "seed variation")
            p.need(width in (None, info["width"]), "row width")
            seen[label], width = info["input"], info["width"]
            if native is not None:
                info.update(exercise(p, key, kind, methods, payload, target, timed))
            rows[key] = info
    return rows


def record(p, panel, directory, frozen, native, binary_hash, timed):
    codes = enrolled(p, panel, directory, frozen)
    env = p.environment() if timed else None
    if timed:
        p.check_env(env)
    factories = p.optimizers()
    rows, failed = {}, []
    manifest = p.unseal(frozen)
    for code in codes:
        try:
            rows.update(program(p, directory, manifest, code,
                                factories[p.FAMILY[code]], native, timed))
        except Exception as exc:
            if timed:
                raise RuntimeError(f"aborting at {code}") from exc
            failed.append(code)
            print(code, type(exc).__name__, str(exc)[:180], file=sys.stderr)
    p.need(not failed, "check failures " + ", ".join(failed))
    p.need(enrolled(p, panel, directory, frozen) == codes, "roster changed")
    if timed:
        return p.seal(dict(schema=SCHEMA, manifest=frozen["sha256"], runtime=env,
                           extension=binary_hash, sequence=list(rows), jobs=rows))


def times(p, key, row):
    p.need(row["order"] == orders(key), key + " schedule")
    ns, warm = row["ns"], row["warmup_ns"]
    p.need(type(ns) is type(warm) is dict and set(ns) == set(warm) == set(METHODS), "methods")
    for m in METHODS:
        p.need(type(ns[m]) is list and len(ns[m]) == 8
               and all(type(v) is int and v > 0 for v in (warm[m], *ns[m])), key + " times")


def verify(p, panel, directory, frozen, envelope, replay=None):
    data = p.unseal(envelope)
    p.need(set(data) == {"schema", "manifest", "runtime", "extension", "sequence", "jobs"}
           and data["schema"] == SCHEMA and data["manifest"] == frozen["sha256"]
           and re.fullmatch("[0-9a-f]{64}", data["extension"]), "record identity")
    p.check_env(data["runtime"])
    codes = enrolled(p, panel, directory, frozen)
    factories, keys = p.optimizers(), []
    p.need(len(data["jobs"]) == len(codes) * 4, "job count")
    manifest = p.unseal(frozen)
    for code in codes:
        expected = program(p, directory, manifest, code, factories[p.FAMILY[code]], replay, False)
        for key, fields in expected.items():
            row = data["jobs"][key]
            p.need(set(row) == set(fields) | {"ns", "order", "warmup_ns"}
                   and p.wire({k: row[k] for k in fields}) == p.wire(fields), key + " evidence")
            times(p, key, row)
            keys.append(key)
    p.need(data["sequence"] == keys, "job order")
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    g = ap.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "check", "measure"):
        g.add_argument("--" + name, action="store_true")
    for name in ("verify", "replay"):
        g.add_argument("--" + name, nargs="+", type=Path)
    ap.add_argument("--panel", choices=("fresh", "original"), default="fresh")
    ap.add_argument("--held-directory", type=Path, help="opaque enrollment only")
    ap.add_argument("--directory", type=Path, default=HERE, help="fresh application directory")
    ap.add_argument("--reject", action="append", default=[], metavar="CODE=reason")
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--native", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    if not __debug__ or args.measure != bool(args.out):
        ap.error("enable checks and supply --out only when measuring")
    if (args.held_directory or args.reject) and not (args.freeze and args.panel == "fresh"):
        ap.error("--held-directory and --reject apply to fresh enrollment only")
    if args.out and (args.out.exists() or args.out.is_symlink()):
        ap.error("new output required")
    p, panel, directory = prior(), args.panel, args.directory.resolve()
    path = args.manifest or HERE / (panel + ".json")
    if args.freeze:
        frozen = freeze(p, panel, args.held_directory or directory, args.reject)
        p.save(path, frozen)
        print(frozen["sha256"], Counter(i["status"] for i in p.unseal(frozen)["entries"].values()))
        return
    frozen = p.read(path)
    native = None if args.verify else binary(args.native)
    if args.verify or args.replay:
        for file in args.verify or args.replay:
            data = verify(p, panel, directory, frozen, p.read(file), native)
            print(file.name, len(data["jobs"]), "verified")
        return
    pin = p.digest(args.native.read_bytes())
    result = record(p, panel, directory, frozen, native, pin, args.measure)
    p.need(p.wire(p.read(path)) == p.wire(frozen)
           and pin == p.digest(args.native.read_bytes()), "manifest or binary drift")
    if result is not None:
        verify(p, panel, directory, frozen, result)
        p.save(args.out, result)
        print(result["sha256"])
    else:
        print("all enrolled checks passed")


if __name__ == "__main__":
    main()
