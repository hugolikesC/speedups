"""Measure the process memory of two checked native query engines on macOS."""

import argparse
import gc
from hashlib import sha256
from importlib import util
import json
from pathlib import Path
import platform
import re
from statistics import median
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import weakref

HERE = Path(__file__).resolve().parent
SCHEMA = "wide-resident-v1"
METHODS = ("Masked", "D")
LIMIT = 250_000_000
MARGIN = 32 * 1024**2
STAGES = ("before", "constructed", "first_live", "warm", "edit_only", "refreshed",
          "cleared", "released", "after_gc")
METRICS = ("virtual_bytes", "rss_bytes", "peak_rss_bytes")
PINS = {
    "wide/native.py": "07162db35a85998f690ee780be4cfb22a4dc3722c2c24151ddedfdc88fa4d43f",
    "memory/probe.py": "c70367e377d2da4aa1b62966ab7faf8facab47f87adc8654133ef4a7ea2cbdd1",
    "wide/D/queries.c": "345c4edc8c8f7b15ee9a044fb7db2280f198503b8d7720b6c5cf96c5022bced3",
    "masked/queries.c": "fc363302b822927a7163131c4ee8f2ea3a356c09f7658b19ff177e162e65f543",
    "masked/build.py": "fb14ab4a18a5b44cd268e91de2c2b641e80243da936387e71353372715b4eab7",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def packed(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(value):
    return sha256(packed(value)).hexdigest()


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def sources():
    return {**PINS, **{f"wide/resident/{f}": file_hash(HERE / f) for f in ("driver.py", "PLAN.md")}}


def matrix(quick):
    # (input count, possible questions, requested roots)
    return {
        "medium": (1024, 512, 128) if quick else (1024, 8192, 2048),
        "sparse": (16384, 4096 if quick else 65536, 32),
        "partial": (16384, 4096, 128) if quick else (16384, 65536, 2048),
        "dense": (16384, 4096, 1024) if quick else (16384, 65536, 16384),
        "wide": (16384, 8192 if quick else 1048576, 32),
    }


def sequence(quick):
    for repetition in range(2 if quick else 6):
        for i, name in enumerate(matrix(quick)):
            order = METHODS[::-1] if (repetition + i) % 2 else METHODS
            for method in order:
                yield repetition, name, method


def describe(width, count, roots, before, after):
    return dict(width=width, count=count, roots=len(roots), payload="borrowed",
                affected=sum(a != b for a, b in zip(before, after)), reached=4 * len(roots),
                roots_sha256=digest(roots), answers_sha256=digest([before, after]))


def reference(width, count, n):
    """Reconstruct root IDs and answers independently of the recursive callback."""
    lanes = count // 4
    stride = lanes // n
    roots, before, after = [], [], []
    for i in range(n):
        lane = i * stride + i % stride
        roots.append(lanes * 3 + lane)
        cells = [(37 * lane + 17 * level) % width for level in range(4)]
        before.append(1_000_000 + max(cells))
        after.append(5_000_000 if 0 in cells else before[-1])
    return describe(width, count, roots, before, after)


def fixture(probe, width, count, n):
    init, roots, edit, before, after = probe.case(width, count, n == 32, False)
    if len(roots) != n:  # The intermediate occupancy takes a subset of dense roots.
        step = len(roots) // n
        choose = tuple(j * step + j % step for j in range(n))
        roots, before, after = (tuple(seq[j] for j in choose) for seq in (roots, before, after))
    require(len(init[0]) == width and init[1] == count and edit == {0: 5_000_000}, "fixture")
    return init, roots, edit, before, after


def module(name, path):
    spec = util.spec_from_file_location(name, path)
    obj = util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def sampler():
    """MACH_TASK_BASIC_INFO on this 64-bit Darwin process, with preallocated output."""
    import ctypes as c
    libc = c.CDLL(None)
    task = c.c_uint.in_dll(libc, "mach_task_self_")
    info = libc.task_info
    info.argtypes = (c.c_uint, c.c_int, c.c_void_p, c.POINTER(c.c_uint))
    info.restype = c.c_int
    # First 3 uint64_t fields are virtual_size, resident_size, resident_size_max.
    # The complete structure occupies 12 natural_t words including 24 trailing bytes.
    buffers = {key: (c.c_uint64 * 6)() for key in STAGES}
    length = c.c_uint()
    address = c.byref(length)

    def sample(key):
        length.value = 12
        require(info(task, 20, buffers[key], address) == 0 and length.value == 12, "task_info")
        require(buffers[key][2] < LIMIT, "worker resident peak limit")

    sysctl = libc.sysctlbyname
    sysctl.argtypes = (c.c_char_p, c.c_void_p, c.POINTER(c.c_size_t), c.c_void_p, c.c_size_t)
    sysctl.restype = c.c_int

    def normal():
        value = c.c_int()
        size = c.c_size_t(c.sizeof(value))
        ok = sysctl(b"kern.memorystatus_vm_pressure_level", c.byref(value), c.byref(size), None, 0)
        require(ok == 0 and size.value == c.sizeof(value) and value.value == 1,
                "cannot confirm normal macOS memory pressure")

    return sample, normal, buffers


def headroom(peak, count):
    # 64-bit Masked has 32 bytes of metadata and 16 mask words at every tested width.
    require(peak + count * 160 + MARGIN < LIMIT, "insufficient measured worker headroom")


def checked(actual, expected):
    require(type(actual) is tuple and actual == expected and all(type(x) is int for x in actual),
            "wrong output or output type")


def worker(base, binary, params):
    import tracemalloc
    probe = module("resident_probe", base / "memory/probe.py")
    sample, normal, buffers = sampler()
    normal()
    make = probe.load_factory("native", base, binary)
    require(not tracemalloc.is_tracing(), "start with allocation tracing disabled")
    gc.disable()
    probe.preflight(make, *probe.case(64, 512, True, False))
    init, roots, edit, before, after = fixture(probe, *params)
    unchanged = {}
    for stage in STAGES:
        sample(stage)
    normal()
    gc.collect()
    sample("before")
    headroom(buffers["before"][2], init[1])
    engine = make(*init)
    marker = weakref.ref(engine)
    sample("constructed")
    checked(engine.apply(unchanged, roots), before)
    sample("first_live")
    checked(engine.apply(unchanged, roots), before)
    sample("warm")
    checked(engine.apply(edit, ()), ())
    sample("edit_only")
    checked(engine.apply(unchanged, roots), after)
    sample("refreshed")
    engine.clear()
    sample("cleared")
    del engine
    require(marker() is None, "engine still alive")
    del marker
    sample("released")
    gc.collect()
    sample("after_gc")
    normal()
    points = {k: dict(zip(METRICS, b[:3])) for k, b in buffers.items()}
    return dict(binary_sha256=file_hash(binary), released=True, points=points,
                fixture=describe(*params[:2], roots, before, after))


def collect(base, quick):
    import os
    for filename, pin in PINS.items():
        require(file_hash(base / filename) == pin, f"changed source {filename}")
    normal = sampler()[1]
    normal()
    native = module("resident_native", base / "wide/native.py")
    require(all(native.SOURCES[k] == v and k not in native.WITHDRAWN for k, v in
                (("Masked", "../masked"), ("D", "D"))), "method selection")
    with TemporaryDirectory() as tmp:
        binaries = {k: native.compile_one(Path(tmp), k).resolve(strict=True) for k in METHODS}
        binary_hashes = {k: file_hash(p) for k, p in binaries.items()}
        trials = []
        for rep, name, method in sequence(quick):
            cmd = [sys.executable, "-I", "-B", "-S", "-bb", str(HERE / "driver.py"),
                   "--native", str(base), "--worker", str(binaries[method]), name]
            if quick:
                cmd.append("--quick")
            row = json.loads(subprocess.check_output(cmd))
            trials.append(dict(repetition=rep, case=name, method=method, **row))
    record = dict(schema=SCHEMA, mode="quick" if quick else "full", sources=sources(),
                  python=platform.python_version(), system="Darwin", release=platform.release(),
                  machine=platform.machine(), page_bytes=os.sysconf("SC_PAGE_SIZE"),
                  binaries=binary_hashes, trials=trials)
    record["sha256"] = digest(record)
    return record


def verify(record):
    require(type(record) is dict and set(record) == {
        "schema", "mode", "sources", "python", "system", "release", "machine", "page_bytes",
        "binaries", "trials", "sha256"}, "record fields")
    require(record["sha256"] == digest({k: v for k, v in record.items() if k != "sha256"}),
            "record checksum")
    require(record["schema"] == SCHEMA and record["mode"] in ("full", "quick"), "schema or mode")
    require(record["sources"] == sources(), "source mismatch")
    require(record["system"] == "Darwin" and all(type(record[k]) is str and
            re.fullmatch(r"[A-Za-z0-9_.-]+", record[k]) for k in ("python", "machine", "release"))
            and re.fullmatch(r"3\.[1-9][0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?", record["python"]), "platform")
    page = record["page_bytes"]
    require(type(page) is int and page >= 4096 and page & (page - 1) == 0, "page size")
    binaries = record["binaries"]
    require(type(binaries) is dict and set(binaries) == set(METHODS)
            and all(type(x) is str and re.fullmatch("[0-9a-f]{64}", x) for x in binaries.values())
            and len(set(binaries.values())) == len(METHODS), "binary identities")
    quick = record["mode"] == "quick"
    cases = {k: reference(*v) for k, v in matrix(quick).items()}
    order = list(sequence(quick))
    rows = record["trials"]
    require(type(rows) is list and len(rows) == len(order), "trial count")
    for row, (rep, name, method) in zip(rows, order):
        identity = dict(repetition=rep, case=name, method=method, released=True,
                        binary_sha256=binaries[method], fixture=cases[name])
        where = f"{name} {method} repetition {rep}"
        require(type(row) is dict and set(row) == set(identity) | {"points"}
                and packed({k: row[k] for k in identity}) == packed(identity), where)
        points = row["points"]
        require(type(points) is dict and set(points) == set(STAGES), where)
        prior = 0
        for stage in STAGES:
            point = points[stage]
            require(type(point) is dict and set(point) == set(METRICS)
                    and all(type(x) is int and x > 0 and x % page == 0 for x in point.values()),
                    f"{where} {stage} byte fields")
            virtual, rss, peak = (point[k] for k in METRICS)
            require(rss <= virtual and max(prior, rss) <= peak < LIMIT, f"{where} {stage} readings")
            prior = peak
        headroom(points["before"]["peak_rss_bytes"], cases[name]["count"])
    return record


def line(*items):
    print("| " + " | ".join(map(str, items)) + " |")


def report(record):
    quick = record["mode"] == "quick"
    print("# Resident memory in isolated query workers\n")
    print(f"{'Smoke matrix' if quick else 'Full matrix'} on CPython {record['python']}, "
          f"Darwin {record['release']} {record['machine']}, {record['page_bytes']:,}-byte pages. "
          f"Each row summarizes {2 if quick else 6} fresh processes.\n")
    print(f"Record SHA-256 is `{record['sha256']}`.\n")
    print("Every root reaches four questions. Table KiB is the logical Masked table size. "
          "It excludes other allocations.\n")
    line("Case", "Possible", "Inputs", "Roots", "Reached", "Changed", "Table KiB")
    line("---", *(["---:"] * 6))
    for name, (width, count, n) in matrix(quick).items():
        case = reference(width, count, n)
        line(name, *(f"{x:,}" for x in (count, width, n, 4*n, case["affected"], count*160//1024)))
    print("\nAll readings below are in KiB. Entries are medians except for the first RSS "
          "change range, which shows the minimum and maximum. Δ subtracts that worker's "
          "own baseline before aggregating. VM is mapped address space. Peak is the "
          "process RSS high-water mark since launch.\n")
    for title, headers, fields in (
        ("Construction and population",
         ("RSS before", "ΔVM built", "ΔRSS built", "RSS first", "ΔRSS first",
          "ΔRSS first range", "ΔRSS warm", "ΔVM warm"),
         (("before", 1, False), ("constructed", 0, True), ("constructed", 1, True),
          ("first_live", 1, False),
          ("first_live", 1, True), ("warm", 1, True), ("warm", 0, True))),
        ("Update and release",
         ("ΔRSS refreshed", "ΔRSS clear", "ΔRSS drop", "ΔRSS GC", "ΔVM drop",
          "Peak before", "Peak through GC"),
         (("refreshed", 1, True), ("cleared", 1, True), ("released", 1, True),
          ("after_gc", 1, True), ("released", 0, True), ("before", 2, False),
          ("after_gc", 2, False))),
    ):
        print(f"## {title}\n")
        line("Case", "Engine", *headers)
        line("---", "---", *(["---:"] * len(headers)))
        for name in matrix(quick):
            for method in METHODS:
                samples = [r["points"] for r in record["trials"]
                           if r["case"] == name and r["method"] == method]
                cells = []
                for stage, index, delta in fields:
                    key = METRICS[index]
                    values = [(p[stage][key] - (p["before"][key] if delta else 0)) // 1024
                              for p in samples]
                    cells.append(f"{median(values):,.0f}")
                    if stage == "first_live" and delta:
                        cells.append(f"{min(values):,} to {max(values):,}")
                line(name, method, *cells)
        print()
    print("First and warm follow the first and second identical requests after dropping "
          "each reply. A single edit precedes the refresh. Drop follows clear and "
          "confirmed engine destruction. GC follows explicit collection. Allocators "
          "can retain pages and RSS can include shared mappings.")


def unique(items):
    obj = dict(items)
    require(len(obj) == len(items), "duplicate JSON key")
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--measure", type=Path, metavar="NEW.json")
    modes.add_argument("--verify", type=Path, metavar="FILE")
    modes.add_argument("--report", type=Path, metavar="FILE")
    modes.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    parser.add_argument("--quick", action="store_true", help="run only the reduced smoke matrix")
    parser.add_argument("--native", type=Path, help="trusted benchmarks/requests/native directory")
    args = parser.parse_args()
    if args.verify or args.report:
        if args.quick or args.native:
            parser.error("--quick and --native are for collection only")
        record = verify(json.loads((args.verify or args.report).read_bytes(), object_pairs_hook=unique))
        if args.report:
            report(record)
        else:
            print("Verified", record["mode"], len(record["trials"]), record["sha256"])
        return
    import sysconfig
    require(sys.implementation.name == "cpython" and sys.version_info >= (3, 10)
            and sys.platform == "darwin" and struct.calcsize("P") == 8
            and not sysconfig.get_config_var("Py_GIL_DISABLED")
            and not sysconfig.get_config_var("Py_DEBUG"),
            "measurement needs regular 64-bit GIL CPython 3.10+ on macOS")
    base = (args.native or HERE.parent.parent).resolve(strict=True)
    if args.worker:
        library, name = args.worker
        print(packed(worker(base, Path(library).resolve(strict=True),
                            matrix(args.quick)[name])).decode("ascii"))
        return
    require(not args.measure.exists(), "select a new output file")
    record = verify(collect(base, args.quick))
    with args.measure.open("xb") as dst:
        dst.write(packed(record) + b"\n")
    print("Verified", record["mode"], len(record["trials"]), record["sha256"])


if __name__ == "__main__":
    main()
