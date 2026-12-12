"""Check whether short-lane accumulation improves on straightforward C counting."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "test"), str(HERE.parent)]
import bench
from bench import encode, require

PLANS = ("one", "two", "portable", "default")


def pins():
    return {p: sha256((HERE / p).read_bytes()).hexdigest()
            for p in ("trial.py", "direct.c", "../scan.c", "../scanner.py", "../test/bench.py")}


def schedule(index):
    rng = Random(711213 + index)
    orders = [list(PLANS)]
    for _ in range(2):
        block = [[PLANS[(i + d) % 4] for d in (0, 1, 3, 2)] for i in range(4)]
        rng.shuffle(block)
        orders.extend(block)
    return orders


def options(system, name):
    flags = bench.flags(system, name)
    return [*flags, "-DTWO_PASSES"] if name == "two" else flags


def build(root):
    from scanner import Scanner
    system = platform.system()
    methods, evidence = {}, {}
    for name in PLANS:
        flags = options(system, name)
        source = HERE / "direct.c" if name in ("one", "two") else HERE.parent / "scan.c"
        path = root / (name + (".dylib" if system == "Darwin" else ".so"))
        start = perf_counter_ns()
        subprocess.run(["cc", *flags, source, "-o", path.name], cwd=root, check=True)
        elapsed = perf_counter_ns() - start
        scanner = Scanner(path)
        methods[name] = scanner.count
        evidence[name] = dict(backend=scanner.backend, flags=flags, build_ns=elapsed,
                              library_sha256=sha256(path.read_bytes()).hexdigest())
    return methods, evidence


def run(index, spec, methods, root):
    info = bench.metadata(*spec)
    kind, _, size, repeats, tile = spec
    if kind == "buffer":
        value = bytearray(b"".join(bench.pieces(tile, size)))
        trial = bench.buffer_trial
    else:
        value = root / "input.tsv"
        with value.open("xb") as f:
            f.writelines(bench.pieces(tile, size))
        trial = bench.file_trial
    require(bench.input_hash(value) == info["sha256"], "generated input")
    truth = [n * repeats for n in info["counts"]]
    rows = []
    for order in schedule(index):
        durations, counts = {}, {}
        for p in order:
            start = perf_counter_ns()
            answer = trial(value, repeats, methods[p])
            durations[p] = perf_counter_ns() - start
            require(answer == truth, (p, index, "count"))
            counts[p] = answer
        rows.append(dict(order=order, ns=durations, counts=counts))
    require(bench.input_hash(value) == info["sha256"], "changed input")
    return dict(info=info, rounds=rows)


def verify(data):
    require(pins() == data["sources"] and set(data["builds"]) == set(PLANS), "sources")
    require(sha256(encode({k: v for k, v in data.items() if k != "sha256"})).hexdigest()
            == data["sha256"], "record")
    for name, row in data["builds"].items():
        require(row["flags"] == options(data["system"], name)
                and row["backend"] in (("portable", "neon") if name == "default" else ("portable",))
                and type(row["build_ns"]) is int and row["build_ns"] > 0
                and len(bytes.fromhex(row["library_sha256"])) == 32, "build")
    for index, (case, spec) in enumerate(zip(data["cases"], bench.specs("full"), strict=True)):
        info = bench.metadata(*spec)
        require(encode(info) == encode(case["info"]), "case")
        want = {p: [n * info["iterations"] for n in info["counts"]] for p in PLANS}
        for item, order in zip(case["rounds"], schedule(index), strict=True):
            require(order == item["order"] and set(item["ns"]) == set(PLANS)
                    and all(type(t) is int and t > 0 for t in item["ns"].values()), "schedule")
            require(encode(item["counts"]) == encode(want), "counter")


def collect():
    data = dict(python=platform.python_version(), implementation=platform.python_implementation(),
                system=platform.system(), machine=platform.machine(), compiler=bench.compiler(),
                sources=pins())
    with TemporaryDirectory() as folder:
        root = Path(folder)
        methods, data["builds"] = build(root)
        data["cases"] = [run(i, spec, methods, root) for i, spec in enumerate(bench.specs("full"))]
    data["sha256"] = sha256(encode(data)).hexdigest()
    verify(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path)
    group.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.verify:
        verify(json.loads(args.verify.read_bytes(), object_pairs_hook=bench.unique))
    else:
        if args.out.exists():
            parser.error("choose a fresh output path")
        data = collect()
        with args.out.open("xb") as stream:
            stream.write(encode(data) + b"\n")
    print("Checked four C implementations on 13 cases.")
