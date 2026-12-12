"""Compare direct counts and three BytePair configurations on synthetic data."""

import argparse
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns


HERE = Path(__file__).resolve().parent
MIB = 1 << 20
METHODS = ["direct", "builtin", "portable", "default"]
ORDERS = ("0132", "1203", "2310", "2103", "1320", "3021", "0231", "3012")
LABELS = tuple(permutations(METHODS))


def require(ok, why):
    if not ok:
        raise ValueError(why)


def encode(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "duplicate JSON field")
    return data


def sources():
    return {f: sha256((HERE / f).read_bytes()).hexdigest()
            for f in ("study.py", "PLAN.md", "bytepair.py", "pair.c", "check.py")}


def schedule(index):
    labels = LABELS[(5 * index + 3) % 24]
    return [[labels[int(c)] for c in row] for row in (ORDERS[-1], *ORDERS)]


def materials():
    csv, paths, jsonl, text = [], [], [], []
    for i in range(1024):
        v = (2654435761 * i + 17) & 0xffffffff
        part = ("notebook", "pen", "folder", "card")[v % 4]
        detail = 'pack of 4, marked ""new""' if i % 7 == 0 else f"stock {v % 97}"
        csv.append(f'{10000 + i},"{part}, size {1 + v % 9}","{detail}",{v % 6800}\r\n')
        folder = ("docs", "assets/icons", "src/tools", ".build/cache")[v % 4]
        suffix = ("md", "svg", "py", "data.tar.gz")[v % 4]
        paths.append(f"project/{folder}/v{i % 13}/{part}_{i:04d}.{suffix}\n")
        event = {"seq": i, "sensor": f"unit-{v % 33}", "ok": i % 31 != 0,
                 "sample": {"rpm": v % 3000, "watts": v % 480}}
        jsonl.append(json.dumps(event, separators=(",", ":")) + "\n")
        place = ("café", "gallery", "riverside kiosk", "market")[i % 4]
        text.append(f"Order {1000 + i} is ready for pickup at the {place}.\n"
                    f"Please collect the {part} by {9 + i % 8} pm on Friday.\n\n")
    csv = "".join(csv).encode("ascii")
    yield "csv", 44, 34, csv
    yield "paths", 47, 46, "".join(paths).encode("ascii")
    yield "jsonl", 123, 58, "".join(jsonl).encode("ascii")
    pixels = bytes(min(255, max(0, (5*x - 140 + (y % 19)*3) // 4))
                   for y in range(256) for x in range(256))
    yield "raster", 0, 255, pixels
    yield "text", 32, 10, "".join(text).encode("utf-8")
    yield "csv_equal", 44, 44, csv


def cases(mode, label, a, b, tile):
    quick = mode == "quick"
    sizes = (512, 65536) if quick else (512, 65536, MIB)
    for size in sizes:
        iterations = 2 if quick else min(8192, 16 * MIB // size)
        yield metadata("buffer", label, a, b, size, iterations, tile)
    yield metadata("file", label, a, b, (1 if quick else 8) * MIB + 733, 1, tile)


def parts(tile, size):
    copies, rem = divmod(size, len(tile))
    for _ in range(copies):
        yield tile
    if rem:
        yield tile[:rem]


def metadata(kind, label, a, b, size, loops, tile):
    h = sha256()
    for part in parts(tile, size):
        h.update(part)
    # Each tile position appears full or full+1 times. Tally directly
    # without running the benchmarked counters, including when a == b.
    full, rem = divmod(size, len(tile))
    x = y = 0
    for i, value in enumerate(tile):
        if value == a:
            x += full + (i < rem)
        if value == b:
            y += full + (i < rem)
    return dict(kind=kind, distribution=label, first=a, second=b, size=size,
                block_size=MIB if kind == "file" else None, iterations=loops,
                sha256=h.hexdigest(), counts=[x, y])


def flags(system, name):
    require(system in ("Darwin", "Linux"), "expected macOS or Linux")
    return ["-O3", "-std=c11", "-fPIC", "-dynamiclib" if system == "Darwin" else "-shared",
            *(["-DSCAN_PORTABLE"] if name == "portable" else [])]


def compiler():
    banner = subprocess.check_output(["cc", "--version"], text=True).splitlines()[0].lower()
    family = "Apple Clang" if "apple clang" in banner else "Clang" if "clang" in banner else "cc"
    version = re.search(r"\b[0-9]+(?:\.[0-9]+)+\b", banner)
    return family + " " + (version[0] if version else "unknown")


def build(folder, system):
    libraries, builds = {"builtin": None}, {}
    for name in METHODS[2:]:
        options = flags(system, name)
        library = name + (".dylib" if system == "Darwin" else ".so")
        command = ["cc", *options, HERE / "pair.c", "-o", library]
        t = perf_counter_ns()
        subprocess.run(command, check=True, cwd=folder)
        elapsed = perf_counter_ns() - t
        libraries[name] = folder / library
        builds[name] = dict(ns=elapsed, flags=options,
                            library_sha256=sha256(libraries[name].read_bytes()).hexdigest())
    return libraries, builds


def setup(a, b, libraries, builds):
    from bytepair import BytePair
    methods, costs = {"direct": None}, {}
    for name, path in libraries.items():
        t = perf_counter_ns()
        pair = BytePair(a, b, library=path)
        costs[name] = perf_counter_ns() - t
        if path is not None:
            require(builds[name].setdefault("backend", pair.backend) == pair.backend, "backend")
        methods[name] = pair
    return methods, costs


def buffers(data, a, b, loops, pair):
    x = y = 0
    if pair is None:
        count = data.count
        if a == b:
            for _ in range(loops):
                x += count(a)
            return x, x
        for _ in range(loops):
            x += count(a)
            y += count(b)
    else:
        count = pair.count
        for _ in range(loops):
            u, v = count(data)
            x += u
            y += v
    return x, y


def file_scan(path, a, b, loops, pair):
    if loops != 1:
        raise ValueError("expected one file pass")
    if pair is not None:
        return pair.count_file(path, MIB)
    x = y = 0
    with path.open("rb", buffering=0) as src:
        buf = bytearray(MIB)
        count = buf.count
        if a == b:
            while n := src.readinto(buf):
                x += count(a, 0, n)
            return x, x
        while n := src.readinto(buf):
            x += count(a, 0, n)
            y += count(b, 0, n)
    return x, y


def fingerprint(value):
    if type(value) is bytearray:
        return sha256(value).hexdigest()
    h = sha256()
    with value.open("rb") as source:
        while block := source.read(MIB):
            h.update(block)
    return h.hexdigest()


def run_case(index, meta, tile, methods, folder):
    chunks = parts(tile, meta["size"])
    if meta["kind"] == "buffer":
        trial = buffers
        data = bytearray()
        for chunk in chunks:
            data.extend(chunk)
    else:
        trial = file_scan
        data = folder / (meta["distribution"] + ".bin")
        with data.open("xb") as out:
            out.writelines(chunks)
    require(fingerprint(data) == meta["sha256"], "fixture digest")
    a, b = meta["first"], meta["second"]
    rows = []
    for j, order in enumerate(schedule(index)):
        loops = meta["iterations"] if j else 1
        expected = tuple(n * loops for n in meta["counts"])
        times, totals = {}, {}
        for name in order:
            pair = methods[name]
            t = perf_counter_ns()
            answer = trial(data, a, b, loops, pair)
            times[name] = perf_counter_ns() - t
            require(answer == expected, f"incorrect {name} answer for case {index}")
            totals[name] = list(answer)
        rows.append(dict(order=order, ns=times, totals=totals))
    require(fingerprint(data) == meta["sha256"], "changed fixture")
    return dict(**meta, warmup=rows[0], rounds=rows[1:])


def collect(mode):
    sys.path.insert(0, str(HERE))
    result = dict(schema="bytepair-v1", mode=mode, methods=METHODS, sources=sources(),
                  implementation=platform.python_implementation(), python=platform.python_version(),
                  system=platform.system(), machine=platform.machine(), compiler=compiler(),
                  setup_ns={}, cases=[])
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        libraries, result["builds"] = build(folder, result["system"])
        for label, a, b, tile in materials():
            methods, result["setup_ns"][label] = setup(a, b, libraries, result["builds"])
            for meta in cases(mode, label, a, b, tile):
                item = run_case(len(result["cases"]), meta, tile, methods, folder)
                result["cases"].append(item)
    result["sha256"] = sha256(encode(result)).hexdigest()
    verify(result)
    return result


def clock(n):
    return type(n) is int and n > 0


def verify(data):
    fields = ("schema mode methods sources implementation python system machine compiler "
              "setup_ns cases builds sha256")
    require(set(data) == set(fields.split()), "top-level fields")
    body = {k: v for k, v in data.items() if k != "sha256"}
    require(sha256(encode(body)).hexdigest() == data["sha256"], "record digest")
    require(data["schema"] == "bytepair-v1" and data["mode"] in ("quick", "full"), "schema")
    require(data["methods"] == METHODS and data["sources"] == sources(), "methods or sources")
    for k in ("implementation", "python", "system", "machine", "compiler"):
        require(type(data[k]) is str and re.fullmatch(r"[\w .+-]+", data[k]), "metadata")
    require(set(data["builds"]) == set(METHODS[2:]), "builds")
    for name, build_info in data["builds"].items():
        require(set(build_info) == {"backend", "flags", "ns", "library_sha256"}, "build fields")
        require(build_info["flags"] == flags(data["system"], name), "build flags")
        backend = build_info["backend"]
        require(backend == "portable" or (name == "default" and backend == "neon"), "backend")
        require(clock(build_info["ns"]) and re.fullmatch("[0-9a-f]{64}", build_info["library_sha256"]),
                "build observations")

    expected = []
    for label, a, b, tile in materials():
        expected.extend(cases(data["mode"], label, a, b, tile))
    require(set(data["setup_ns"]) == {row["distribution"] for row in expected}, "setups")
    for costs in data["setup_ns"].values():
        require(set(costs) == set(METHODS[1:]) and all(map(clock, costs.values())), "setup clocks")
    for i, (item, spec) in enumerate(zip(data["cases"], expected, strict=True)):
        require(set(item) == set(spec) | {"warmup", "rounds"}, "case fields")
        require(encode({k: item[k] for k in spec}) == encode(spec), "different inputs")
        rows = [item["warmup"], *item["rounds"]]
        for j, (row, order) in enumerate(zip(rows, schedule(i), strict=True)):
            require(set(row) == {"order", "ns", "totals"} and row["order"] == order, "order")
            require(set(row["ns"]) == set(METHODS) and all(map(clock, row["ns"].values())),
                    "trial clocks")
            loops = spec["iterations"] if j else 1
            correct = {m: [n * loops for n in spec["counts"]] for m in METHODS}
            require(encode(row["totals"]) == encode(correct), "incorrect trial output")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--out", type=Path, help="new record, requires a compiler")
    modes.add_argument("--verify", type=Path, help="check an existing record offline")
    parser.add_argument("--quick", action="store_true", help="reduced smoke run with --out")
    args = parser.parse_args()
    if args.verify is not None:
        if args.quick:
            parser.error("--quick requires --out")
        data = json.loads(args.verify.read_bytes(), object_pairs_hook=unique)
        verify(data)
        print(f"Verified {data['mode']} record with {len(data['cases'])} cases.")
    else:
        if args.out.exists():
            parser.error("--out requires a new path")
        data = collect("quick" if args.quick else "full")
        with args.out.open("xb") as stream:
            stream.write(encode(data) + b"\n")
        print(f"Saved and verified {data['mode']} record.")


if __name__ == "__main__":
    main()
