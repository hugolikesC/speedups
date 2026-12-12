"""Collect and verify native nested-query allocation records using tracemalloc."""

import argparse
import gc
from importlib import util
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import tracemalloc


HERE = Path(__file__).resolve().parent
WIDE = HERE.parent
BASE = WIDE.parent
SOURCES = {"NativeDirect": "../direct", "Masked": "../masked",
           "A": "A", "B": "B", "D": "D", "E": "E"}
SCHEMA = "wide-memory-v1"


def module(name, path):
    spec = util.spec_from_file_location(name, path)
    obj = util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


probe = module("memory_probe", BASE / "memory/probe.py")
require = probe.require


def fingerprints():
    files = {name: BASE / name for name in (
        "wide/memory/driver.py", "wide/memory/PLAN.md", "wide/native.py",
        "memory/probe.py", "direct/build.py", "masked/build.py")}
    for location in SOURCES.values():
        source = location[3:] if location.startswith("../") else "wide/" + location
        files[source + "/queries.c"] = WIDE / location / "queries.c"
    return {name: probe.file_hash(path) for name, path in files.items()}


def scenarios(quick):
    count, widths = (512, (64, 1024)) if quick else (8192, (64, 1024, 4096, 16384))
    for width in widths:
        for sparse in (True, False):
            for owned in (False, True):
                yield width, count, sparse, owned
    for owned in (False, True):
        yield 16384, 4096 if quick else 65536, True, owned


def fixture(width, count, sparse, owned):
    args = probe.case(width, count, sparse, owned)
    init, roots, edit, before, after = args
    lanes = count // 4
    n = 32 if sparse else lanes
    step = lanes // n
    ids = tuple(3 * lanes + k * step + k % step for k in range(n))
    require(roots == ids and len(before) == len(after) == n, "wrong root selection")
    require(init[1] == count and len(init[0]) == width and edit == {0: 5000000},
            "wrong question or input count or edit")
    # Walk the requested chains to predict the affected outputs independently.
    touched = []
    for root in roots:
        q = root
        while q >= 0:
            if (37 * (q % lanes) + 17 * (q // lanes)) % width == 0:
                touched.append(root)
                break
            q -= lanes
    changed = [r for r, b, a in zip(roots, before, after) if b != a]
    require(touched == changed and changed and changed[0] == roots[0], "edit propagation")
    if sparse and width == 16384:
        require(changed == [roots[0]], "expected only the first sparse root to change")
    info = dict(width=width, count=count, roots=n, affected=len(changed),
                roots_sha256=probe.sha(ids), payload="computed" if owned else "borrowed")
    return args, info


def worker(binary, quick):
    require(not tracemalloc.is_tracing(), "start with tracing disabled")
    binary = binary.resolve(strict=True)
    make = probe.load_factory("native", BASE, binary)
    gc.disable()
    trials = []
    for params in scenarios(quick):
        args, info = fixture(*params)
        trials.append({**info, **probe.measure(make, *args)})
        del args
    return dict(binary_sha256=probe.file_hash(binary), trials=trials)


def collect(quick):
    require(sys.implementation.name == "cpython", "requires CPython")
    record = dict(schema=SCHEMA, mode="quick" if quick else "full",
                  python=platform.python_version(), system=platform.system(),
                  machine=platform.machine(), pointer_bytes=struct.calcsize("P"),
                  sources=fingerprints(), methods={})
    native = module("wide_native", WIDE / "native.py")
    with TemporaryDirectory() as temp:
        for label, location in SOURCES.items():
            require(native.SOURCES[label] == location and label not in native.WITHDRAWN,
                    f"check the method inventory for {label}")
            binary = native.compile_one(Path(temp), label)
            digest = probe.file_hash(binary)
            cmd = [sys.executable, "-I", "-B", "-S", "-bb", str(HERE / "driver.py"),
                   "--worker", str(binary)]
            if quick:
                cmd.append("--quick")
            item = json.loads(subprocess.check_output(cmd))
            require(item["binary_sha256"] == digest, "binary changed")
            record["methods"][label] = item
    record["sha256"] = probe.sha(record)
    return record


def natural(n):
    return type(n) is int and n >= 0


def validate(record):
    require(set(record) == {"schema", "mode", "python", "system", "machine", "pointer_bytes",
                            "methods", "sources", "sha256"}, "record fields")
    require(record["schema"] == SCHEMA and record["mode"] in ("quick", "full"), "format")
    unsigned = {k: v for k, v in record.items() if k != "sha256"}
    require(record["sha256"] == probe.sha(unsigned), "record checksum")
    require(record["sources"] == fingerprints(), "source mismatch")
    require(all(type(record[k]) is str and record[k] for k in ("system", "machine", "python"))
            and type(record["pointer_bytes"]) is int
            and record["pointer_bytes"] in (4, 8), "platform")
    expected = []
    for params in scenarios(record["mode"] == "quick"):
        args, info = fixture(*params)
        expected.append(dict(**info, answers_sha256=probe.sha(args[-2:])))
    require(set(record["methods"]) == set(SOURCES), "method inventory")
    digests, sizes = set(), {}
    for label in SOURCES:
        result = record["methods"][label]
        require(set(result) == {"binary_sha256", "trials"}, label)
        digest = result["binary_sha256"]
        require(type(digest) is str and len(digest) == 64 and
                all(c in "0123456789abcdef" for c in digest) and digest not in digests,
                f"binary hash for {label}")
        digests.add(digest)
        require(len(result["trials"]) == len(expected), f"case count for {label}")
        for i, (row, meta) in enumerate(zip(result["trials"], expected)):
            where = f"{label} trial {i}"
            require(set(row) == set(meta) | {"current_bytes", "peak_first_bytes",
                    "peak_through_release_bytes", "reply_sizeof", "acyclic_release"}, where)
            require(all(type(row[k]) is type(v) and row[k] == v for k, v in meta.items()), where)
            live = row["current_bytes"]
            require(set(live) == set(probe.STAGES) and all(map(natural, live.values())), where)
            current = [live[k] for k in probe.STAGES]
            first, peak = row["peak_first_bytes"], row["peak_through_release_bytes"]
            require(natural(first) and natural(peak) and first >= max(current[:3])
                    and peak >= max(first, *current[:-1]), where)
            size = row["reply_sizeof"]
            require(row["acyclic_release"] is True and natural(size) and size > 0 and
                    size == sizes.setdefault(row["roots"], size), where)
    return record


def line(*items):
    print("| " + " | ".join(map(str, items)) + " |")


def report(record):
    print("# Native query allocations\n")
    print(f"{record['mode'].capitalize()} matrix on CPython {record['python']}, "
          f"{record['system']} {record['machine']}, {8 * record['pointer_bytes']}-bit pointers.\n")
    print(f"Record SHA-256 is `{record['sha256']}`.\n")
    if record["mode"] == "quick":
        print("Smoke run with smaller question counts.\n")
    print("Method columns show traced bytes. Changed gives the number of roots affected "
          "by the single edit. Each root evaluates four questions. Borrowed results reuse inputs. "
          "Computed results add one per level.\n")
    groups = [record["methods"][label]["trials"] for label in SOURCES]
    for title, metric in (("Live after dropping the first reply", "first_live"),
                          ("Peak through release, before explicit collection", None)):
        print(f"## {title}\n")
        line("Questions", "Inputs", "Roots", "Changed", "Answers", *SOURCES)
        line(*(["---:"] * 4), "---", *(["---:"] * len(SOURCES)))
        for rows in zip(*groups):
            case = rows[0]
            nums = [r["current_bytes"][metric] if metric else r["peak_through_release_bytes"]
                    for r in rows]
            line(case["count"], case["width"], case["roots"], case["affected"],
                 case["payload"], *(f"{v:,}" for v in nums))
        print()
    print("## Largest recorded value at each checkpoint\n")
    print("Maxima can come from different cases. Only the peak row includes transient work.\n")
    line("Stage", *SOURCES)
    line("---", *(["---:"] * len(SOURCES)))
    for stage in probe.STAGES:
        line(stage, *(f"{max(r['current_bytes'][stage] for r in rows):,}" for rows in groups))
    line("peak through first reply", *(f"{max(r['peak_first_bytes'] for r in rows):,}"
                                       for rows in groups))
    print("\nInputs, builds and library loading precede tracing. Native allocations that bypass "
          "CPython's traced allocators, stack space and allocator overhead can be missed. "
          "These counts do not measure physical memory or execution speed.")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON keys")
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--measure", type=Path, metavar="NEW.json", help="collect a new record")
    group.add_argument("--verify", type=Path, metavar="FILE", help="check a saved record")
    group.add_argument("--report", type=Path, metavar="FILE", help="check and print Markdown")
    group.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--quick", action="store_true", help="collect or require the smoke matrix")
    args = parser.parse_args()
    try:
        if args.worker:
            print(probe.packed(worker(args.worker, args.quick)).decode("ascii"))
            return
        if args.measure:
            require(not args.measure.exists(), "choose a new output file")
            record = validate(collect(args.quick))
            with args.measure.open("xb") as out:
                out.write(probe.packed(record) + b"\n")
        else:
            raw = (args.verify or args.report).read_bytes()
            record = validate(json.loads(raw, object_pairs_hook=unique))
            require(not args.quick or record["mode"] == "quick", "expected a quick record")
        if args.report:
            report(record)
        else:
            print(f"Verified {record['mode']} record {record['sha256']}")
    except (KeyError, OSError, TypeError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
