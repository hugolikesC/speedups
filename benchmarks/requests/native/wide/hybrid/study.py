"""Replay or measure Hybrid on the already published wide-query applications."""
from __future__ import annotations

import argparse
import gc
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WIDE = HERE.parent
sys.path.insert(0, str(WIDE))
import confirm
from confirm import t, wide as w, study as protocol

SCHEMA = "wide-hybrid-v1"
NATIVE = ("NativeDirect", "Masked", "A", "B", "D", "E", "Hybrid")
METHODS = (*NATIVE, "Control")
HYBRID = "b689d6209b885a0963dbaf5d5dda3e06314ec15ddd1886eff969008add21473b"
VERSIONS = ("313", "315")
ARCHIVE = {
    "test": ("c2f0731b635b8e1ebf8bf7cf7e144ed2bac23828d47142f3a97b2d8d3eaeaeb7",
             "574c6d46c9445d9aa2a1211c786ed425593e07c4f7e812fccfda9f11b5324481"),
    "project": ("a9417169d6d41c68220cd39e8d67f58d5e484bf33da1064a0cb137e6be61f89f",
                "0d66978c2b5b52e07d8478bb03b8456cdcecc3cf7ca47eb963e09970a217ce71"),
    "sealed": ("d553bce38acd1ca2e73f4fb9650f775991805d76327094d297136847a92642c6",
               "5c64b32010b917f7fc78ea96b696094d2327a0601b4dd301a84cfe7c6a57963d"),
    "development": ("b1c2dc14740fdc03e3d87efc65d16704e21c48d6184e5250ba5fb6c4cef1767b",
                    "4926effd371d98c6c18bf2525188e2ad657ca8283015ce1914623134c9334b27"),
}


def checksum(data):
    return t.fingerprint({k: v for k, v in data.items() if k != "sha256"})


def archive(stage):
    """Require both frozen records and regenerate the predecessor's method and input pins."""
    t.need(stage in ARCHIVE, "stage")
    prior = confirm.evidence(stage)
    choice = w.decision(stage)
    meta = None
    for version, pin in zip(VERSIONS, ARCHIVE[stage], strict=True):
        data = t.read(WIDE / f"{stage}-{version}.json")
        t.need(data["sha256"] == checksum(data) == pin and data["sources"] == prior
               and data["choice"] == choice and data["stage"] == stage, "archived record")
        rows = {key: item["info"] for key, item in data["cases"].items()}
        t.need(meta is None or t.wire(rows) == t.wire(meta), "archived metadata drift")
        meta = rows
    local = ["queries.c", "check.py", "study.py", "STUDY.md", "../confirm.py",
             "../../review/check_edges.py", "../../../verification/review.py"]
    local += [f"../{name}/check.py" for name in w.native.CHALLENGERS]
    pins = {f: t.digest((HERE / f).read_bytes()) for f in local}
    t.need(pins["queries.c"] == HYBRID, "Hybrid source drift")
    return dict(local=pins, prior=prior, records=list(ARCHIVE[stage])), meta


def orders(key):
    return [["Hybrid" if m == "Trusted" else m for m in row] for row in w.orders(key)]


def factories(root, mode):
    """Use the previous compiler. Only an explicit measurement reads setup clocks."""
    native = w.native
    t.need(tuple(native.SOURCES) == NATIVE[:-1] and not native.WITHDRAWN, "native methods")
    t.need(t.digest((HERE / "queries.c").read_bytes()) == HYBRID, "Hybrid source drift")
    native.SOURCES["Hybrid"] = "hybrid"
    try:
        if mode == "measure":
            return native.factories(root)
        if mode == "audit":
            native.audit(root, NATIVE)
        makers = {}
        for name in NATIVE:
            if mode == "audit":
                binary, = (root / name / "lib").glob("_fastqueries.*")
                if name == "Hybrid":
                    subprocess.run([sys.executable, "-I", "-B", "-S", "-bb", "-X", "dev",
                                    HERE / "check.py", binary], check=True)
            else:
                binary = native.compile_one(root, name)
            makers[name] = native.prior.load(binary, "hybrid_" + name)
        t.need(len({type(make((), 0, int)) for make in makers.values()}) == len(NATIVE),
               "duplicate extension types")
        return makers, None
    finally:
        del native.SOURCES["Hybrid"]


def trace(make, sample, expected):
    """Record ordered calculation IDs including nested calls, with frame boundaries."""
    initial, count, compute, frames = sample
    calls = []

    def counted(q, read, ask):
        calls.append(q)
        return compute(q, read, ask)

    engine = make(initial, count, counted)
    trace_rows, replies = [], []
    for edits, requests in frames:
        replies.append(engine.apply(edits, requests))
        trace_rows.append(tuple(calls))
        calls.clear()
    del engine
    protocol.compare(replies, expected, "traced")
    return trace_rows


def instrument(engines, sample, expected, calls):
    reference = trace(engines["E"], sample, expected)
    t.need(trace(engines["Hybrid"], sample, expected) == reference, "Hybrid and E call trace")
    t.need(sum(map(len, reference)) == calls["Hybrid"] == calls["E"], "exact count")
    for name in NATIVE[:-2]:
        t.need(protocol.count_calls(engines[name], sample, expected) == calls[name],
               (name, "callback count"))


def samples(stage, archived, engines=None):
    # The original generators, validators, control choice and work diagnostics.
    seen = set()
    with confirm.extend():
        for key, sample, info, answers, makers in w.samples(stage):
            t.need(key not in seen and key in archived, key)
            seen.add(key)
            old = archived[key]["calls"]
            t.need(all(old[k] == v for k, v in info["calls"].items()) and
                   t.wire(dict(info, calls=old)) == t.wire(archived[key]), (key, "identity"))
            calls = {name: old[name] for name in NATIVE[:-1]}
            calls["Hybrid"] = old["E"]
            control = makers["Control"]
            calls["Control"] = protocol.count_calls(control, sample, answers)
            if engines is not None:
                instrument(engines, sample, answers, calls)
            t.need(protocol.signature(sample) == info["input_sha256"], (key, "mutation"))
            yield key, sample, dict(info, calls=calls), answers, control
        t.need(seen == set(archived) and len(seen) == w.STAGES[stage], "stream inventory")


def measure(root, stage):
    t.need(os.environ.get("PYTHONHASHSEED") == t.HASH_SEED and not sys.flags.ignore_environment,
           "set PYTHONHASHSEED=280173 without -I or -E")
    sources, archived = archive(stage)
    engines, builds = factories(root, "measure")
    data = dict(schema=SCHEMA, stage=stage, sources=sources, builds=builds,
                implementation=platform.python_implementation(), python=platform.python_version(),
                system=platform.system(), machine=platform.machine(), hash_seed=t.HASH_SEED, cases={})
    for key, sample, info, answers, control in samples(stage, archived, engines):
        print(stage, key, file=sys.stderr, flush=True)
        makers = dict(engines, Control=control)
        rounds = []
        gc.collect()
        for order in orders(key):
            ns = {}
            for name in order:
                gc.collect(0)
                ns[name], outputs = protocol.timed(makers[name], sample)
                protocol.compare(outputs, answers, (key, name))
                t.need(protocol.signature(sample) == info["input_sha256"], "input mutation")
                del outputs
            rounds.append(dict(order=order, ns=ns, checked=info["output_sha256"]))
        data["cases"][key] = dict(info=info, rounds=rounds)
    data["sha256"] = checksum(data)
    return verify(data)


def verify(data, engines=None):
    t.need(set(data) == {"schema", "stage", "sources", "builds", "implementation",
                         "python", "system", "machine", "hash_seed", "cases", "sha256"}
           and data["schema"] == SCHEMA and data["sha256"] == checksum(data), "record digest")
    t.need(data["implementation"] == "CPython" and data["hash_seed"] == t.HASH_SEED
           and re.fullmatch(r"3\.\d+\.\d+(?:(?:a|b|rc)\d+)?", data["python"])
           and all(re.fullmatch(r"[\w.-]+", data[k]) for k in ("machine", "system")), "runtime")
    t.need(set(data["builds"]) == set(NATIVE), "native methods")
    for build in data["builds"].values():
        t.need(set(build) == {"binary_sha256", "build_ns", "load_ns"} and
               re.fullmatch("[0-9a-f]{64}", build["binary_sha256"]) and
               all(type(build[k]) is int and build[k] > 0 for k in ("build_ns", "load_ns")),
               "build evidence")
    t.need(len({b["binary_sha256"] for b in data["builds"].values()}) == len(NATIVE),
           "duplicate binary")
    stage = data["stage"]
    sources, archived = archive(stage)
    t.need(data["sources"] == sources and set(data["cases"]) == set(archived), "sources or streams")
    for key, item in data["cases"].items():
        t.need(set(item) == {"info", "rounds"} and type(item["rounds"]) is list, key)
        for r, order in zip(item["rounds"], orders(key), strict=True):
            t.need(set(r) == {"order", "ns", "checked"} and r["order"] == order and
                   r["checked"] == archived[key]["output_sha256"] and set(r["ns"]) == set(METHODS)
                   and all(type(n) is int and n > 0 for n in r["ns"].values()), (key, "rounds"))
    for key, _, info, _, _ in samples(stage, archived, engines):
        t.need(t.wire(info) == t.wire(data["cases"][key]["info"]), (key, "metadata or calls"))
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--audit", action="store_true")
    modes.add_argument("--measure", choices=ARCHIVE)
    modes.add_argument("--verify", type=Path, nargs="+")
    modes.add_argument("--replay", type=Path, nargs="+")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("enable checks")
    if args.measure and (not args.out or args.out.exists()):
        parser.error("choose a new file with --out")
    if args.out and not args.measure:
        parser.error("--out requires --measure")
    if args.verify:
        for path in args.verify:
            verify(t.read(path))
            print("Verified", path.name)
        return
    with TemporaryDirectory() as folder:
        root = Path(folder)
        if args.measure:
            t.save(args.out, measure(root, args.measure))
        elif args.audit:
            engines, _ = factories(root, "audit")
            for stage in ARCHIVE:
                count = sum(1 for _ in samples(stage, archive(stage)[1], engines))
                print("Audited", stage, count, flush=True)
        else:
            engines, _ = factories(root, "replay")
            for path in args.replay:
                verify(t.read(path), engines)
                print("Replayed", path.name)


if __name__ == "__main__":
    main()
