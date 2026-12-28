"""Compare traced allocations of five checked native query engines."""

import argparse
from array import array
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
import tracemalloc
import weakref

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
SCHEMA = "hybrid-allocations-v1"
WIDTH = 16384
METHODS = ("Hybrid", "D", "E", "B", "Masked")
CASES = ("sparse", "partial", "dense", "kits")
STAGES = ("constructed", "first", "warm", "edit_only", "refreshed",
          "cleared", "released", "after_gc")
PINS = {
    "wide/hybrid/queries.c": "b689d6209b885a0963dbaf5d5dda3e06314ec15ddd1886eff969008add21473b",
    "wide/D/queries.c": "345c4edc8c8f7b15ee9a044fb7db2280f198503b8d7720b6c5cf96c5022bced3",
    "wide/E/queries.c": "cea8d0141c6bcf627921b35431a601d0bb2f3cb042dbba3985da4fc67a4e78c1",
    "wide/B/queries.c": "e48ec1f315669b494e25359f024cc6d045e97202beb7b2524c5caef77bcf58cf",
    "masked/queries.c": "fc363302b822927a7163131c4ee8f2ea3a356c09f7658b19ff177e162e65f543",
    "masked/build.py": "fb14ab4a18a5b44cd268e91de2c2b641e80243da936387e71353372715b4eab7",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def packed(value):
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":")).encode("ascii")


def digest(value):
    return sha256(packed(value)).hexdigest()


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def sources():
    for path, pin in PINS.items():
        require(file_hash(BASE / path) == pin, "changed source " + path)
    return {**PINS, **{"wide/hybrid/" + f: file_hash(HERE / f)
                       for f in ("allocations.py", "ALLOCATIONS.md")}}


def order(quick):
    for rep in range(1 if quick else len(METHODS)):
        for i, case in enumerate(CASES):
            start = (rep + i) % len(METHODS)
            for method in METHODS[start:] + METHODS[:start]:
                yield rep, case, method


def empty(count):
    return array("I", [0]) * (count + WIDTH)


def stats(histogram, count):
    """Question counts followed by input read counts, as little-endian uint32."""
    require(histogram.itemsize == 4, "requires 32-bit unsigned int")
    calls, reads = sum(histogram[:count]), sum(histogram[count:])
    if sys.byteorder == "big":
        histogram = histogram[:]
        histogram.byteswap()
    return dict(calls=calls, reads=reads, sha256=sha256(histogram).hexdigest())


def fixture(case, quick):
    """Compute answers and predicted activity without running any query engine."""
    count = 4096 if quick else 65536
    lanes = count // 4
    n = {"sparse": 32, "partial": lanes // 8, "kits": lanes // 4}.get(case, lanes)
    step = lanes // n
    roots = tuple(3 * lanes + j * step + j % step for j in range(n))
    initial = tuple(range(1_000_000, 1_000_000 + WIDTH))
    edit = {0: 5_000_000}
    before, after = [], []
    cold, exact, folded = (empty(count) for _ in range(3))
    if case == "kits":
        cold[0] = cold[count] = 1  # One shared fee question reads input zero.
        for q in roots:
            k = q % lanes
            cold[q] = 1
            total = initial[0]
            for j in range(15):
                slot = (j + 1) * 1024 + (k // 2**(j % 5)) % 1024
                cold[count + slot] += 1
                total += initial[slot]
            before.append(total)
            after.append(total + edit[0] - initial[0])
        exact = folded = cold  # All kits depend on that fee.
    else:
        for root in roots:
            lane = root % lanes
            cells = [(37 * lane + 17 * level) % WIDTH for level in range(4)]
            before.append(1_000_000 + max(cells))
            after.append(edit[0] if 0 in cells else before[-1])
            for level, i in enumerate(cells):
                q = level * lanes + lane
                prefix = cells[:level + 1]
                for hist, affected in ((cold, True), (exact, 0 in prefix),
                                       (folded, any(x % 1024 == 0 for x in prefix))):
                    if affected:
                        hist[q] += 1
                        hist[count + i] += 1
    info = dict(width=WIDTH, count=count, roots=n, changed=sum(a != b for a, b in zip(before, after)),
                inputs_sha256=digest((initial, edit)), roots_sha256=digest(roots),
                answers_sha256=digest((before, after)))
    args = initial, roots, edit, tuple(before), tuple(after)
    return args, info, (cold, exact, folded)


class Program:
    """Counters are external fixed-size buffers allocated before tracing."""
    __slots__ = ("count", "lanes", "kits", "events", "__weakref__")

    def __init__(self, count, kits, events):
        self.count, self.lanes, self.kits, self.events = count, count // 4, kits, events

    def __call__(self, q, read, ask):
        events = self.events
        events[q] += 1
        if self.kits:
            if q == 0:
                events[self.count] += 1
                return read(0)
            total = ask(0)
            kit = q - 3 * self.lanes
            for j in range(1, 16):
                i = (j << 10) + ((kit >> ((j - 1) % 5)) & 1023)
                events[self.count + i] += 1
                total += read(i)
            return total
        level, lane = divmod(q, self.lanes)
        i = (lane * 37 + level * 17) % WIDTH
        events[self.count + i] += 1
        value = read(i)
        return max(value, ask(q - self.lanes)) if level else value


def checked(reply, expected):
    require(type(reply) is tuple and reply == expected, "wrong reply")
    for x in reply:
        require(type(x) is int, "wrong scalar type")


def worker(binary, case, method, quick):
    require(not tracemalloc.is_tracing(), "start with tracing disabled")
    key = file_hash(binary)
    spec = util.spec_from_file_location("_fastqueries", binary)
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    make = module.make
    checked(make((3,), 1, lambda q, read, ask: read(0)).apply({}, (0,)), (3,))
    args, info, expected = fixture(case, quick)
    initial, roots, edit, before, after = args
    count = info["count"]
    cold, changed, idle = (empty(count) for _ in range(3))
    fn = Program(count, case == "kits", idle)
    callback_ref = weakref.ref(fn)
    unchanged = {}
    samples = array("Q", [0]) * (2 * len(STAGES))

    def sample(i):
        samples[2 * i], samples[2 * i + 1] = tracemalloc.get_traced_memory()

    gc.disable()
    gc.collect()
    tracemalloc.start(1)
    try:
        engine = make(initial, count, fn)
        sample(0)
        fn.events = cold
        checked(engine.apply(unchanged, roots), before)
        sample(1)
        fn.events = idle
        checked(engine.apply(unchanged, roots), before)
        sample(2)
        checked(engine.apply(edit, ()), ())
        sample(3)
        fn.events = changed
        checked(engine.apply(unchanged, roots), after)
        sample(4)
        fn.events = idle
        engine.clear()
        sample(5)
        engine_ref = weakref.ref(engine)
        del engine, fn
        require(engine_ref() is None and callback_ref() is None, "late release")
        del engine_ref
        sample(6)
        gc.collect()
        sample(7)
    finally:
        tracemalloc.stop()
    require(cold == expected[0] and changed == expected[refresh(method)]
            and not any(idle), "unexpected calls or reads")
    return dict(binary_sha256=key, released=True, answers_sha256=info["answers_sha256"],
                first=stats(cold, count), refresh=stats(changed, count), idle_events=sum(idle),
                points={s: list(samples[2*i:2*i+2]) for i, s in enumerate(STAGES)})


def refresh(method):
    return 2 if method in ("Masked", "D") else 1


def compile_one(tmp, label):
    rel = {"Hybrid": "wide/hybrid", "Masked": "masked"}.get(label, "wide/" + label)
    directory = tmp / label
    directory.mkdir()
    for path in ("masked/build.py", rel + "/queries.c"):
        dest = directory / Path(path).name
        dest.write_bytes((BASE / path).read_bytes())
        require(file_hash(dest) == PINS[path], "build input mismatch")
    cmd = [sys.executable, "-I", "-B", "-S", directory / "build.py", directory / "lib"]
    return Path(subprocess.check_output(cmd, text=True).strip()).resolve(strict=True)


def collect(quick):
    record = dict(schema=SCHEMA, mode="quick" if quick else "full", sources=sources(),
                  python=platform.python_version(), system=platform.system(),
                  machine=platform.machine(), pointer_bytes=struct.calcsize("P"),
                  cases={c: fixture(c, quick)[1] for c in CASES}, trials=[])
    with TemporaryDirectory() as tmp:
        binaries = {label: compile_one(Path(tmp), label) for label in METHODS}
        record["binaries"] = {k: file_hash(path) for k, path in binaries.items()}
        for rep, case, method in order(quick):
            cmd = [sys.executable, "-I", "-B", "-S", "-bb", HERE / "allocations.py",
                   "--worker", binaries[method], case, method]
            if quick:
                cmd.append("--quick")
            data = json.loads(subprocess.check_output(cmd))
            record["trials"].append(dict(repetition=rep, case=case, method=method, **data))
    record["sha256"] = digest(record)
    return record


def verify(record):
    fields = {"schema", "mode", "sources", "python", "system", "machine", "pointer_bytes",
              "cases", "trials", "binaries", "sha256"}
    require(type(record) is dict and set(record) == fields, "record fields")
    require(record["schema"] == SCHEMA and record["mode"] in ("quick", "full"), "format")
    require(record["sha256"] == digest({k: v for k, v in record.items() if k != "sha256"}),
            "record checksum")
    require(record["sources"] == sources(), "source mismatch")
    require(record["system"] in ("Darwin", "Linux")
            and re.fullmatch(r"[A-Za-z0-9_.-]+", record["machine"])
            and re.fullmatch(r"3\.[1-9][0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?", record["python"])
            and type(record["pointer_bytes"]) is int and record["pointer_bytes"] in (4, 8),
            "platform")
    hashes = record["binaries"]
    require(type(hashes) is dict and set(hashes) == set(METHODS)
            and all(re.fullmatch("[0-9a-f]{64}", x) for x in hashes.values())
            and len(set(hashes.values())) == len(METHODS), "binary hashes")
    quick = record["mode"] == "quick"
    cases, events = {}, {}
    for case in CASES:
        _, info, hist = fixture(case, quick)
        cases[case] = info
        events[case] = [stats(x, info["count"]) for x in hist]
    require(packed(record["cases"]) == packed(cases), "case mismatch")
    rows, seq = record["trials"], list(order(quick))
    require(type(rows) is list and len(rows) == len(seq), "trial count")
    for row, (rep, case, method) in zip(rows, seq):
        expected = dict(repetition=rep, case=case, method=method, binary_sha256=hashes[method],
                        released=True, answers_sha256=cases[case]["answers_sha256"],
                        first=events[case][0], refresh=events[case][refresh(method)], idle_events=0)
        where = f"{case} {method} repetition {rep}"
        require(type(row) is dict and set(row) == set(expected) | {"points"}
                and packed({k: row[k] for k in expected}) == packed(expected), where)
        points = row["points"]
        require(type(points) is dict and set(points) == set(STAGES), where)
        peak = 0
        for stage in STAGES:
            point = points[stage]
            require(type(point) is list and len(point) == 2
                    and all(type(v) is int and v >= 0 for v in point)
                    and point[1] >= max(peak, point[0])
                    and (point[0] or stage in ("released", "after_gc")), f"{where} {stage}")
            peak = point[1]
    return record


def line(*cells):
    print("| " + " | ".join(map(str, cells)) + " |")


def report(record):
    print("# Traced allocations of checked native query engines\n")
    reps = len(record["trials"]) // (len(CASES) * len(METHODS))
    unit = "observation" if reps == 1 else "observations"
    print(f"CPython {record['python']} on {record['system']} {record['machine']} "
          f"with {8 * record['pointer_bytes']}-bit pointers. "
          f"The {record['mode']} matrix has {reps} {unit} per method and case.\n")
    if record["mode"] == "quick":
        print("Reduced smoke check only. Do not pool these rows with the full matrix.\n")
    print(f"Record SHA-256 is {record['sha256']}.\n")
    rows = {(c, m): [r for r in record["trials"] if r["case"] == c and r["method"] == m]
            for c in CASES for m in METHODS}
    print("## Verified work\n")
    print("Each pair gives calls to compute and input reads. All methods agreed on the "
          "initial work. The refreshed columns group methods by index tracking. "
          "The unchanged and edit-only requests triggered no computations.\n")
    line("Case", "Possible", "Inputs", "Roots", "Changed", "First", "Hybrid, E, B refresh",
         "D, Masked refresh")
    line("---", *(["---:"] * 7))

    def pair(case, method, key):
        data = rows[case, method][0][key]
        return f"{data['calls']:,} / {data['reads']:,}"

    for case in CASES:
        meta = record["cases"][case]
        line(case, *(f"{meta[k]:,}" for k in ("count", "width", "roots", "changed")),
             pair(case, "Hybrid", "first"), pair(case, "Hybrid", "refresh"),
             pair(case, "D", "refresh"))
    print("\n## Allocation checkpoints in bytes\n")
    print("The first row for each case shows the median and observed range after dropping "
          "the first reply. Other rows show medians. Peaks are cumulative and include "
          "replies, transient work and sampling. The kits case computes new integers "
          "and changes a shared fee. The three chain cases reuse input integers.\n")
    line("Case", "Checkpoint", *METHODS)
    line("---", "---", *(["---:"] * len(METHODS)))
    stages = (("first", 0), ("constructed", 0), ("warm", 0), ("edit_only", 0),
              ("refreshed", 0), ("cleared", 0), ("released", 0), ("after_gc", 0),
              ("first", 1), ("after_gc", 1))
    for case in CASES:
        for stage, column in stages:
            label = ("peak through " if column else "") + stage.replace("_", " ")
            values = []
            for method in METHODS:
                sample = [r["points"][stage][column] for r in rows[case, method]]
                value = f"{median(sample):,}"
                if stage == "first" and column == 0:
                    value += f" ({min(sample):,}–{max(sample):,})"
                values.append(value)
            line(case, label, *values)
    print("\nTracing starts after imports, input preparation and counter allocation. "
          "All engine and callback weak references expired before collection. "
          "Counts exclude untraced native allocations, stacks and allocator overhead. "
          "They cannot establish resident memory, leaks or speed.")


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, metavar="NEW.json", help="measure to a new file")
    mode.add_argument("--verify", type=Path, metavar="FILE", help="validate without running C")
    mode.add_argument("--report", type=Path, metavar="FILE", help="verify and print Markdown")
    mode.add_argument("--worker", nargs=3, help=argparse.SUPPRESS)
    parser.add_argument("--quick", action="store_true", help="produce or require smoke records")
    args = parser.parse_args()
    try:
        if args.worker:
            path, case, method = args.worker
            require(case in CASES and method in METHODS, "worker selection")
            print(packed(worker(Path(path), case, method, args.quick)).decode("ascii"))
            return
        if args.out:
            require(args.out.parent.is_dir() and not args.out.exists() and not args.out.is_symlink(),
                    "choose a new output path in an existing directory")
            data = verify(collect(args.quick))
            with args.out.open("xb") as stream:
                stream.write(packed(data) + b"\n")
        else:
            raw = (args.verify or args.report).read_bytes()
            data = verify(json.loads(raw, object_pairs_hook=unique))
            require(not args.quick or data["mode"] == "quick", "expected a quick record")
        if args.report:
            report(data)
        else:
            print(f"Verified {data['mode']} record {data['sha256']}")
    except (KeyError, OSError, RuntimeError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
