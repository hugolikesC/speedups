"""Compare two bytearray counts with portable and default builds of scan.c."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns


HERE = Path(__file__).resolve().parent
METHODS = ["builtin", "portable", "default"]
ORDERS = ("012", "021", "210", "102", "120", "201")
BLOCK = 65536
MIB = 1 << 20


def require(ok, why):
    if not ok:
        raise ValueError(why)


def encode(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON field")
    return result


def sources():
    files = ("bench.py", "README.md", "../scan.c", "../scanner.py", "../check.py")
    return {f: sha256((HERE / f).read_bytes()).hexdigest() for f in files}


def schedule(index):
    order = [ORDERS[(index + i) % 6] for i in range(-1, 6)]
    return [[METHODS[int(c)] for c in row] for row in order]


def log_tile():
    """A deterministic block of 2,048 synthetic tab-separated access records."""
    records = []
    for i in range(2048):
        v = (2654435761 * i + 17) & 0xffffffff
        clock = f"2025-01-{1 + i // 96:02d}T{(i // 4) % 24:02d}:{15 * (i % 4):02d}:00Z"
        method = "POST" if i % 9 == 2 else "GET"
        path = ("/items/", "/search?q=", "/catalog/page/", "/images/")[v % 4]
        status = 404 if i % 31 == 4 else 200
        row = f"{clock}\t{method}\t{path}{v % 5003}\t{status}\t{v % 200000}\t{v % 431}ms\n"
        records.append(row.encode("ascii"))
    return b"".join(records)


def specs(mode):
    quick = mode == "quick"
    sizes = (64, 2048, BLOCK) if quick else (64, 512, 2048, BLOCK, MIB, 16 * MIB)
    mixed = log_tile()
    for label, tile in (("mixed", mixed), ("all_lf", b"\n" * BLOCK)):
        for n in sizes:
            loops = min(8, BLOCK // n) if quick else min(16384, 32 * MIB // n)
            yield "buffer", label, n, loops, tile
    yield "file", "mixed", (3 * BLOCK if quick else 32 * MIB) + 37, 1, mixed


def pieces(tile, n):
    copies, remainder = divmod(n, len(tile))
    for _ in range(copies):
        yield tile
    if remainder:
        yield tile[:remainder]


def metadata(kind, label, size, loops, tile):
    h = sha256()
    for part in pieces(tile, size):
        h.update(part)
    full, rem = divmod(size, len(tile))
    # An independent scalar tally of tile positions, weighted by the number
    # of times each position occurs in the complete test input.
    lf = tabs = 0
    for i, value in enumerate(tile):
        if value == 10:
            lf += full + (i < rem)
        elif value == 9:
            tabs += full + (i < rem)
    counts = [lf, tabs]
    return dict(kind=kind, distribution=label, size=size, iterations=loops, counts=counts,
                block_size=BLOCK if kind == "file" else None, sha256=h.hexdigest())


def flags(system, method):
    require(system in ("Darwin", "Linux"), "local build requires macOS or Linux")
    return ["-O3", "-std=c11", "-fPIC", "-dynamiclib" if system == "Darwin" else "-shared",
            *(["-DSCAN_PORTABLE"] if method == "portable" else [])]


def compiler():
    # Record a version, not the full banner, paths or environment.
    line = subprocess.check_output(["cc", "--version"], text=True).splitlines()[0]
    family = ("Apple Clang" if "apple clang" in line.lower() else
              "Clang" if "clang" in line.lower() else "cc")
    match = re.search(r"\b[0-9]+(?:\.[0-9]+)+\b", line)
    return family + " " + (match[0] if match else "unknown")


def build(folder, system):
    sys.path.insert(0, str(HERE.parent))
    from scanner import Scanner
    methods, evidence = {"builtin": None}, {}
    for name in METHODS[1:]:
        options = flags(system, name)
        file = name + (".dylib" if system == "Darwin" else ".so")
        cmd = ["cc", *options, HERE.parent / "scan.c", "-o", file]
        t = perf_counter_ns()
        subprocess.run(cmd, cwd=folder, check=True)
        elapsed = perf_counter_ns() - t
        path = folder / file
        t = perf_counter_ns()
        scanner = Scanner(path)
        loaded = perf_counter_ns() - t
        methods[name] = scanner.count
        evidence[name] = dict(backend=scanner.backend, flags=options, ns=elapsed, load_ns=loaded,
                              library_sha256=sha256(path.read_bytes()).hexdigest())
    return methods, evidence


def buffer_trial(buf, loops, scan):
    lf = tabs = 0
    if scan is None:
        count = buf.count
        for _ in range(loops):
            lf += count(10)
            tabs += count(9)
    else:
        size = len(buf)
        for _ in range(loops):
            a, b = scan(buf, size)
            lf += a
            tabs += b
    return [lf, tabs]


def file_trial(path, loops, scan):
    lf = tabs = 0
    for _ in range(loops):
        buf = bytearray(BLOCK)
        with path.open("rb", buffering=0) as source:
            if scan is None:
                count = buf.count
                while n := source.readinto(buf):
                    lf += count(10, 0, n)
                    tabs += count(9, 0, n)
            else:
                while n := source.readinto(buf):
                    a, b = scan(buf, n)
                    lf += a
                    tabs += b
    return [lf, tabs]


def input_hash(value):
    if type(value) is bytearray:
        return sha256(value).hexdigest()
    h = sha256()
    with value.open("rb") as source:
        while block := source.read(MIB):
            h.update(block)
    return h.hexdigest()


def case(index, spec, methods, folder):
    info = metadata(*spec)
    kind, _, size, loops, tile = spec
    if kind == "buffer":
        trial = buffer_trial
        value = bytearray()
        for part in pieces(tile, size):
            value.extend(part)
    else:
        trial = file_trial
        value = folder / "log.tsv"
        with value.open("xb") as out:
            out.writelines(pieces(tile, size))
    require(input_hash(value) == info["sha256"], "incorrect generated input")
    truth = [n * loops for n in info["counts"]]
    rows = []
    for i, order in enumerate(schedule(index)):
        row = dict(order=order, totals={})
        if i:
            row["ns"] = {}
        for name in order:
            scan = methods[name]
            if i:
                t = perf_counter_ns()
                result = trial(value, loops, scan)
                row["ns"][name] = perf_counter_ns() - t
            else:
                result = trial(value, loops, scan)
            require(result == truth, f"incorrect {name} totals in case {index}")
            row["totals"][name] = result
        rows.append(row)
    require(input_hash(value) == info["sha256"], "input changed during measurement")
    return dict(**info, warmup=rows[0], rounds=rows[1:])


def measure(mode):
    result = dict(schema="scan-v1", mode=mode, python=platform.python_version(),
                  implementation=platform.python_implementation(), system=platform.system(),
                  machine=platform.machine(), compiler=compiler(), methods=METHODS,
                  sources=sources())
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        methods, result["builds"] = build(folder, result["system"])
        result["cases"] = [case(i, spec, methods, folder) for i, spec in enumerate(specs(mode))]
    result["sha256"] = sha256(encode(result)).hexdigest()
    verify(result)
    return result


def integer(n):
    return type(n) is int and n > 0


def verify(record):
    fields = ("schema mode python implementation system machine compiler methods sources "
              "builds cases sha256")
    require(set(record) == set(fields.split()), "record fields")
    body = {k: v for k, v in record.items() if k != "sha256"}
    require(record["sha256"] == sha256(encode(body)).hexdigest(), "record digest")
    require(record["schema"] == "scan-v1" and record["mode"] in ("quick", "full"), "design")
    require(record["sources"] == sources() and record["methods"] == METHODS, "source or methods")
    for k in ("python", "implementation", "system", "machine", "compiler"):
        require(type(record[k]) is str and re.fullmatch(r"[\w .+-]+", record[k]), "metadata")
    builds = record["builds"]
    require(set(builds) == set(METHODS[1:]), "missing build")
    for name, b in builds.items():
        require(set(b) == {"backend", "flags", "ns", "load_ns", "library_sha256"}, "build fields")
        require(b["flags"] == flags(record["system"], name), "build flags")
        require(b["backend"] == "portable" or (name == "default" and b["backend"] == "neon"),
                "unexpected backend")
        require(re.fullmatch("[0-9a-f]{64}", b["library_sha256"]), "binary digest")
        require(integer(b["ns"]) and integer(b["load_ns"]), "build clocks")

    for i, (item, spec) in enumerate(zip(record["cases"], specs(record["mode"]), strict=True)):
        info = metadata(*spec)
        require(set(item) == set(info) | {"warmup", "rounds"}, "case fields")
        require(encode({k: item[k] for k in info}) == encode(info), "input or iteration count")
        expected = {m: [n * info["iterations"] for n in info["counts"]] for m in METHODS}
        rows = [item["warmup"], *item["rounds"]]
        for j, (row, order) in enumerate(zip(rows, schedule(i), strict=True)):
            keys = {"order", "totals", "ns"} if j else {"order", "totals"}
            require(set(row) == keys and row["order"] == order, "warmup or order")
            require(encode(row["totals"]) == encode(expected), "incorrect output")
            if j:
                require(set(row["ns"]) == set(METHODS) and all(map(integer, row["ns"].values())),
                        "invalid clocks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="new JSON file, build and run locally")
    group.add_argument("--verify", type=Path, help="check a saved record without compiling")
    parser.add_argument("--quick", action="store_true", help="small smoke run with --out")
    args = parser.parse_args()
    if args.verify is not None:
        if args.quick:
            parser.error("--quick only applies to --out")
        record = json.loads(args.verify.read_bytes(), object_pairs_hook=unique)
        verify(record)
        print(f"Verified {record['mode']} record with {len(record['cases'])} cases.")
    else:
        if args.out.exists():
            parser.error("--out requires a new file")
        record = measure("quick" if args.quick else "full")
        with args.out.open("xb") as out:
            out.write(encode(record) + b"\n")
        print(f"Saved and verified {record['mode']} record.")


if __name__ == "__main__":
    main()
