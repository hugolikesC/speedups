"""Measure the package and archived BytePair wrappers over one native library."""

import argparse
from functools import cache
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import platform
import re
import runpy
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
PACKAGE = ROOT / "speedups"
ARCHIVE = HERE.parent
C_DIGEST = "5e5085c84d2eb8fdc9091dbb704684d737b2b6bbbb8486c99203039d56fb5428"
PINS = {
    "package/bytepair.py": "d0034861ed804f11ec8293aa7efe5f3a3e23493b7cc78f766edc9519e3e228ed",
    "archive/bytepair.py": "c76a2cc5c762721bd46dec5faffe6494699f30b27b0a88aaa1724e6950843aaa",
    "package/pair.c": C_DIGEST,
    "archive/pair.c": C_DIGEST,
}
METHODS = ("direct", "builtin", "archive", "package")
LABELS = tuple(permutations(METHODS))
ORDERS = ("0132", "1203", "2310", "2103", "1320", "3021", "0231", "3012")
TARGETS = {"distinct": (10, 61), "equal": (10, 10)}
MIB = 1 << 20
BLOCK = 65536
GUARD = b"\n=\0!" * 1024
SIZES = {512: "512 B", 2048: "2 KiB", 4096: "4 KiB", BLOCK: "64 KiB", MIB: "1 MiB"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encoded(data):
    return json.dumps(data, ensure_ascii=True, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def sources():
    pins = {f"{name}/{file}": sha256((where / file).read_bytes()).hexdigest()
            for name, where in (("package", PACKAGE), ("archive", ARCHIVE))
            for file in ("pair.c", "bytepair.py")}
    require(pins == PINS, "wrapper or C source differs from the planned version")
    pins.update({name: sha256((HERE / name).read_bytes()).hexdigest()
                 for name in ("trial.py", "PLAN.md")})
    return pins


def schedule(index):
    labels = LABELS[(7 * index + 3) % len(LABELS)]
    return [[labels[int(c)] for c in row] for row in (ORDERS[-1], *ORDERS)]


@cache
def tile():
    rows = []
    for i in range(1024):
        name = ("studio", "outdoor", "café", "night")[i % 4]
        rows.append(f"[preset-{i:04d}]\nlabel={name} {i % 19}\n"
                    f"width={320 + 16 * (i % 101)}\nheight={240 + 8 * (i % 73)}\n"
                    f"enabled={'true' if i % 7 else 'false'}\n\n")
    return "".join(rows).encode("utf-8")


@cache
def facts(size, prefix):
    # Hash the selected bytes and storage separately, independent of materialization.
    whole, tail = divmod(size, len(tile()))
    h = sha256()
    for _ in range(whole):
        h.update(tile())
    h.update(tile()[:tail])
    selected = h.hexdigest()
    if prefix:
        h.update(GUARD)
    counts = {10: 0, 61: 0}
    for i, byte in enumerate(tile()):
        if byte in counts:
            counts[byte] += whole + (i < tail)
    return selected, h.hexdigest(), counts


def designs(mode):
    quick = mode == "quick"
    shapes = [(kind, size, prefix) for size in SIZES if not quick or size <= 4096
              for kind in ("bytes", "bytearray") for prefix in (False, True)]
    shapes.append(("file", (2 * BLOCK if quick else 4 * MIB) + 1379, False))
    for kind, size, prefix in shapes:
        selected, storage, counts = facts(size, prefix)
        loops = 2 if quick else min(2048, 4 * MIB // size)
        for label, (a, b) in TARGETS.items():
            yield dict(kind=kind, size=size, prefix=prefix, targets=label, first=a, second=b,
                       iterations=1 if kind == "file" else loops, sha256=selected,
                       storage_sha256=storage, storage_bytes=size + (len(GUARD) if prefix else 0),
                       counts=[counts[a], counts[b]], block_size=BLOCK if kind == "file" else None)


def flags(system):
    require(system in ("Darwin", "Linux"), "builds require macOS or Linux")
    return ["-O3", "-std=c11", "-fPIC", "-dynamiclib" if system == "Darwin" else "-shared"]


def compiler():
    banner = subprocess.check_output(["cc", "--version"], text=True).splitlines()[0].lower()
    family = "Apple Clang" if "apple clang" in banner else "Clang" if "clang" in banner else "cc"
    match = re.search(r"\b[0-9]+(?:\.[0-9]+)+\b", banner)
    return family + " " + (match[0] if match else "unknown")


def build(folder, system):
    import ctypes
    path = folder / ("pair.dylib" if system == "Darwin" else "pair.so")
    options = flags(system)
    command = ["cc", *options, PACKAGE / "pair.c", "-o", path.name]
    start = perf_counter_ns()
    subprocess.run(command, cwd=folder, check=True)
    compile_ns = perf_counter_ns() - start
    start = perf_counter_ns()
    handle = ctypes.CDLL(str(path))
    load_ns = perf_counter_ns() - start
    handle.pair_uses_neon.argtypes = ()
    handle.pair_uses_neon.restype = ctypes.c_int
    info = dict(ns=compile_ns, load_ns=load_ns, flags=options,
                backend="neon" if handle.pair_uses_neon() else "portable",
                library_sha256=sha256(path.read_bytes()).hexdigest())
    return path, handle, info


def bind(path, backend):
    sys.path.insert(0, str(ROOT))
    from speedups import bytepair
    require(Path(bytepair.__file__).resolve() == PACKAGE / "bytepair.py", "wrong package")
    archived = runpy.run_path(str(ARCHIVE / "bytepair.py"))["BytePair"]
    methods, costs = {}, {}
    for label, (a, b) in TARGETS.items():
        methods[label], costs[label] = {"direct": None}, {}
        for name, cls, library in (("builtin", bytepair.BytePair, None),
                                   ("archive", archived, path), ("package", bytepair.BytePair, path)):
            start = perf_counter_ns()
            pair = cls(a, b, library=library)
            costs[label][name] = perf_counter_ns() - start
            require(pair.backend == (backend if library is not None else "builtin"), "dispatch")
            methods[label][name] = pair
    return methods, costs


def buffer_trial(data, a, b, length, loops, pair):
    x = y = 0
    if pair is None:
        count = data.count
        if a == b:
            if length is None:
                for _ in range(loops):
                    x += count(a)
            else:
                for _ in range(loops):
                    x += count(a, 0, length)
            return x, x
        if length is None:
            for _ in range(loops):
                x += count(a)
                y += count(b)
        else:
            for _ in range(loops):
                x += count(a, 0, length)
                y += count(b, 0, length)
    else:
        count = pair.count
        if length is None:
            for _ in range(loops):
                u, v = count(data)
                x += u
                y += v
        else:
            for _ in range(loops):
                u, v = count(data, length)
                x += u
                y += v
    return x, y


def file_trial(path, a, b, length, loops, pair):
    if loops != 1 or length is not None:
        raise ValueError("one complete file pass required")
    if pair is not None:
        return pair.count_file(path, BLOCK)
    x = y = 0
    with path.open("rb", buffering=0) as source:
        block = bytearray(BLOCK)
        count = block.count
        if a == b:
            while n := source.readinto(block):
                x += count(a, 0, n)
            return x, x
        while n := source.readinto(block):
            x += count(a, 0, n)
            y += count(b, 0, n)
    return x, y


def materialize(spec, path):
    if spec["kind"] == "file" and path.exists():
        return path
    size = spec["size"]
    raw = (tile() * (1 + size // len(tile())))[:size]
    if spec["kind"] == "file":
        path.write_bytes(raw)
        return path
    if spec["prefix"]:
        raw += GUARD
    return bytearray(raw) if spec["kind"] == "bytearray" else raw


def check_input(value, spec):
    raw = value.read_bytes() if spec["kind"] == "file" else value
    require(len(raw) == spec["storage_bytes"]
            and sha256(raw).hexdigest() == spec["storage_sha256"]
            and sha256(memoryview(raw)[:spec["size"]]).hexdigest() == spec["sha256"],
            "different input bytes")


def observe(index, spec, methods, path):
    data = materialize(spec, path)
    check_input(data, spec)
    trial = file_trial if spec["kind"] == "file" else buffer_trial
    a, b, loops = spec["first"], spec["second"], spec["iterations"]
    length = spec["size"] if spec["prefix"] else None
    expected = tuple(n * loops for n in spec["counts"])
    rows = []
    for order in schedule(index):
        ns, totals = {}, {}
        for name in order:
            pair = methods[name]
            start = perf_counter_ns()
            answer = trial(data, a, b, length, loops, pair)
            ns[name] = perf_counter_ns() - start
            require(answer == expected, (index, name, "wrong totals"))
            totals[name] = list(answer)
        rows.append(dict(order=order, ns=ns, totals=totals))
    check_input(data, spec)
    return dict(**spec, warmup=rows[0], rounds=rows[1:])


def collect(mode):
    result = dict(schema="bytepair-package-v1", mode=mode, methods=list(METHODS),
                  implementation=platform.python_implementation(), python=platform.python_version(),
                  machine=platform.machine(), system=platform.system(), sources=sources(),
                  compiler=compiler())
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        path, handle, result["build"] = build(folder, result["system"])
        methods, result["setup_ns"] = bind(path, result["build"]["backend"])
        result["cases"] = [observe(i, spec, methods[spec["targets"]], folder / "presets.txt")
                           for i, spec in enumerate(designs(mode))]
        del methods, handle
    result["sha256"] = sha256(encoded(result)).hexdigest()
    verify(result)
    return result


def valid_clocks(values, names):
    return (set(values) == set(names)
            and all(type(value) is int and value > 0 for value in values.values()))


def verify(record):
    fields = ("schema mode methods implementation python machine system sources compiler "
              "build setup_ns cases sha256")
    require(set(record) == set(fields.split()), "record fields")
    body = {k: v for k, v in record.items() if k != "sha256"}
    require(sha256(encoded(body)).hexdigest() == record["sha256"], "record digest")
    require(record["schema"] == "bytepair-package-v1" and record["mode"] in ("quick", "full"),
            "design")
    require(record["sources"] == sources() and record["methods"] == list(METHODS), "source pins")
    for field in ("python", "implementation", "system", "machine", "compiler"):
        require(type(record[field]) is str and re.fullmatch(r"[\w .+-]+", record[field]), "metadata")
    info = record["build"]
    require(set(info) == {"flags", "library_sha256", "ns", "load_ns", "backend"}
            and info["flags"] == flags(record["system"]) and info["backend"] in ("neon", "portable")
            and re.fullmatch("[0-9a-f]{64}", info["library_sha256"])
            and all(type(info[k]) is int and info[k] > 0 for k in ("ns", "load_ns")), "build")
    require(set(record["setup_ns"]) == set(TARGETS)
            and all(valid_clocks(v, METHODS[1:]) for v in record["setup_ns"].values()), "setup")
    cases = zip(record["cases"], designs(record["mode"]), strict=True)
    for index, (item, spec) in enumerate(cases):
        require(set(item) == set(spec) | {"warmup", "rounds"}
                and encoded({k: item[k] for k in spec}) == encoded(spec), "case inputs")
        truth = {m: [n * spec["iterations"] for n in spec["counts"]] for m in METHODS}
        for row, order in zip([item["warmup"], *item["rounds"]], schedule(index), strict=True):
            require(set(row) == {"order", "ns", "totals"} and row["order"] == order,
                    "warmup or measured order")
            require(valid_clocks(row["ns"], METHODS), "clocks")
            require(encoded(row["totals"]) == encoded(truth), "counts")


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "duplicate JSON key")
    return data


def read(path):
    data = json.loads(path.read_bytes(), object_pairs_hook=unique)
    verify(data)
    return data


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|---|" + "---:|" * (len(header) - 1))
    for row in rows:
        require(len(header) == len(row), "table shape")
        print("| " + " | ".join(row) + " |")
    print()


def timings(item):
    return {m: median(row["ns"][m] for row in item["rounds"]) / item["iterations"]
            for m in METHODS}


def report(records):
    require(len({r["mode"] for r in records}) == 1, "cannot mix smoke and full records")
    quick = records[0]["mode"] == "quick"
    print("# BytePair package and archive" + (" · smoke test" if quick else "") + "\n")
    print("Each run uses one build of identical C source. Times per scan are medians "
          "of eight balanced trial totals divided by their iteration count. The first "
          "warmup is excluded. Both native configurations use built-ins below 2 KiB. "
          "Equal targets count LF twice in the answer. The package uses one built-in "
          "count for that case and the archive uses two.\n")
    print("## Buffer comparisons\n")
    print("Each cell shows archive / package and the change in ns per scan "
          "(package minus archive). Above 1× means a quicker package call. A positive "
          "change means extra time. Distinct targets are LF and the = sign. Prefix "
          "tests exclude a 4 KiB tail of unused storage.\n")
    sizes = [n for n in SIZES if not quick or n <= 4096]
    buffers, controls, files, builds, bindings = [], [], [], [], []
    for record in records:
        version = record["implementation"] + " " + record["python"]
        build_info = record["build"]
        index = {(c["targets"], c["kind"], c["prefix"], c["size"]): timings(c)
                 for c in record["cases"]}
        for targets in TARGETS:
            costs = record["setup_ns"][targets]
            bindings.append([version, targets, *(f"{costs[m]/1000:.2f}" for m in METHODS[1:])])
            for kind in ("bytes", "bytearray"):
                for prefix in (False, True):
                    label = kind + (" prefix" if prefix else " full")
                    row = [version, targets, label]
                    for n in sizes:
                        t = index[targets, kind, prefix, n]
                        a, p = t["archive"], t["package"]
                        row.append(f"{a/p:.3f}× ({p-a:+,.0f})")
                    buffers.append(row)
            for small in (True, False):
                group = [t for (label, kind, _, n), t in index.items()
                         if label == targets and kind != "file" and (n < 2048) == small]
                row = [version, targets, "512 B" if small else "≥2 KiB"]
                for method in METHODS[:3]:
                    ratios = [t[method] / t["package"] for t in group]
                    wins = sum(value > 1 for value in ratios)
                    row.append(f"{min(ratios):.3f}–{max(ratios):.3f}× ({wins}/{len(group)})")
                controls.append(row)
            t, = [v for (label, kind, _, _), v in index.items() if label == targets and kind == "file"]
            files.append([version, targets, *(f"{t[m]/1e6:.3f}" for m in METHODS),
                          f"{t['archive']/t['package']:.3f}×", f"{t['direct']/t['package']:.3f}×"])
        builds.append([version, record["system"], record["machine"], record["compiler"],
                       build_info["backend"], f"{build_info['ns']/1e6:.3f}",
                       f"{build_info['load_ns']/1e6:.3f}"])
    table(["Python", "Targets", "Input", *(SIZES[n] for n in sizes)], buffers)
    print("## Controls\n")
    print("For each buffer group, the range covers the smallest and largest ratios "
          "of the named method to package native. Parentheses show cases where package "
          "native had a lower median than that method. Direct counts once for equal "
          "targets. Builtin uses the package without a library.\n")
    table(["Python", "Targets", "Length", "Direct / package", "Builtin / package",
           "Archive / package"], controls)
    size = (2 * BLOCK if quick else 4 * MIB) + 1379
    print("## Primed file reads\n")
    print(f"Median milliseconds per open, read and close of {size:,} bytes "
          "with 64 KiB blocks. Each configuration uses the same file.\n")
    table(["Python", "Targets", "Direct", "Builtin", "Archive", "Package",
           "Archive / package", "Direct / package"], files)
    print("## Setup\n")
    print("Single observations in ms outside the trials. Load measures the first "
          "explicit CDLL open after importing ctypes. Per-target constructor observations "
          "are recorded separately. See the [plan](PLAN.md) for scope and limits.\n")
    table(["Python", "OS", "Machine", "Compiler", "Backend", "Build", "Load"], builds)
    print("Constructor observations in µs with the library already open. "
          "The fixed call order can favor later bindings.\n")
    table(["Python", "Targets", "Builtin", "Archive", "Package"], bindings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--out", type=Path, help="compile and write a new recording")
    actions.add_argument("--verify", type=Path, help="verify a record offline")
    actions.add_argument("--report", type=Path, nargs="+", help="verify and print Markdown")
    parser.add_argument("--quick", action="store_true", help="smaller smoke run with --out")
    args = parser.parse_args()
    if args.quick and args.out is None:
        parser.error("--quick requires --out")
    if args.report:
        report([read(path) for path in args.report])
    elif args.verify is not None:
        data = read(args.verify)
        print(f"Verified {data['mode']} record with {len(data['cases'])} cases.")
    else:
        if args.out.exists():
            parser.error("--out requires a new path")
        data = collect("quick" if args.quick else "full")
        with args.out.open("xb") as output:
            output.write(encoded(data) + b"\n")
        print(f"Saved and verified {data['mode']} record.")


if __name__ == "__main__":
    main()
