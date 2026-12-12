"""Charge the package imports and explicit helper while exporting entire dashboards."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
from statistics import median
from tempfile import TemporaryDirectory

import trial as previous
from trial import packed, digest, require

HERE = Path(__file__).resolve().parent
EAGER = previous.ROOT / "benchmarks/imports/eager.py"
METHODS = ("json", "layout", "eager", "lazy", "helper", "native")
ROUNDS = 12

# Keep the direct implementations, prebuilt import, conversion and writing identical.
WORKER = previous.WORKER.replace('if method == "package":', '''if method == "helper":
    sys.path.insert(0, modules)
    from speedups.fastrows import load
    with open("library.txt", encoding="utf-8") as name:
        make = load(name.read())

    def bind(names):
        return make(names).encode

elif method in ("eager", "lazy"):
    if method == "eager":
        modules += "/early"''')


def schedule():
    # In each six-round block each method visits every position exactly once
    # and each neighboring pair occurs once in each direction.
    for r in range(ROUNDS + 1):
        for passes in ((32, 1) if r % 2 else (1, 32)):
            for delta in (0, 1, -1, 2, -2, 3):
                yield r, passes, METHODS[(r + delta + (passes == 32)) % 6]


def pins():
    return {**previous.sources(), "package.py": digest(Path(__file__).read_bytes()),
            "worker": digest(WORKER.encode()), "eager": digest(EAGER.read_bytes())}


def collect():
    data, expected = previous.prepare()
    result = dict(sources=pins(), python=platform.python_version(), system=platform.system(),
                  machine=platform.machine(), input_sha256=digest(data))
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        early = folder / "early"
        early.mkdir()
        modules = previous.snapshot(folder)
        require(modules == previous.snapshot(early), "source tree changed")
        (early / "speedups/__init__.py").write_bytes(EAGER.read_bytes())
        result["package_files"] = modules
        result["extension"] = previous.build_once(folder / "native")
        binary, = (folder / "native").glob("_fastrows*.so")
        (folder / "library.txt").write_text("native/" + binary.name, encoding="utf-8")
        (folder / "input.json").write_bytes(data)
        (folder / "worker.py").write_text(WORKER, encoding="utf-8")
        result["samples"] = [previous.sample(folder, r, p, name, expected)
                             for r, p, name in schedule()]
        require((folder / "input.json").read_bytes() == data, "input mutation")
    result["sha256"] = digest(packed(result))
    verify(result)
    return result


def verify(record):
    require(record["sha256"] == digest(packed({k: v for k, v in record.items() if k != "sha256"})),
            "record digest")
    require(record["sources"] == pins(), "sources")
    for k in ("python", "system", "machine"):
        require(type(record[k]) is str and record[k], k)
    files = record["package_files"]
    require(all(previous.is_hash(x) for x in files.values()) and
            files["fixed.py"] == previous.PINS[previous.FIXED], "historical module digests")
    require(files["__init__.py"] == "484f66adafb7e35dec2cb479e04f5c93219398f1d4655672eed9063626bdf858"
            and files["fastrows.py"] == "93218cc2488217f1a87935d4e25cae379f2369a4badba85246a84f70d4746fc0",
            "import implementations")
    lib = record["extension"]
    require(previous.is_hash(lib["sha256"]) and all(previous.positive(lib[k])
            for k in ("bytes", "build_ns", "load_ns")), "library")
    data, expected = previous.prepare()
    require(record["input_sha256"] == digest(data), "input")
    hashes = {count: digest(expected * count) for count in (1, 32)}
    for s, (r, p, name) in zip(record["samples"], schedule(), strict=True):
        require(previous.positive(s["ns"]), "clock")
        row = dict(round=r, passes=p, method=name, ns=s["ns"], bytes=p*len(expected), sha256=hashes[p])
        require(packed(s) == packed(row), "order or output")


def report():
    print("# Package startup and dashboard exports\n")
    print("Each measurement starts a new interpreter, reads the [prepared input](PLAN.md), "
          "writes 64 JSON lines per pass to a regular file and exits. A pass is 233,585 bytes. "
          "The [driver](package.py) compares every byte. The longer run repeats the same "
          "four projects 32 times. Filesystem caches can be warm.\n")
    print("JSON and Layout are the [original controls](RESULTS.md). Eager and Lazy use "
          "the same checked Python FixedRows with different package initializers. "
          "Helper imports speedups.fastrows from the lazy package, reads a relative "
          "file name and calls load. Native imports the same prebuilt extension directly. "
          "Both use the original checked [C source](../native/rows.c). The build and a "
          "first test import happen before the rounds.\n")
    print(f"Values are median ms over {ROUNDS} rounds after one warmup, without package "
          "bytecode. Direct takes the faster of JSON and Layout by median per row. Wins "
          "compare matched rounds against that one choice. Ratios above one favor the "
          "denominator.\n")
    rows, wins = [], []
    for version in ("313", "315"):
        path = f"package-{version}.json"
        rec = json.loads((HERE / path).read_bytes(), object_pairs_hook=previous.unique)
        verify(rec)
        require(rec["python"].startswith("3." + version[1:] + "."), "version")
        for count in (1, 32):
            sample = [s for s in rec["samples"] if s["passes"] == count and s["round"]]
            values = {m: [s["ns"] for s in sample if s["method"] == m] for m in METHODS}
            times = {m: median(v) for m, v in values.items()}
            direct = min(("json", "layout"), key=times.get)
            key = [f'[{rec["python"]}]({path})', str(count)]
            rows.append([*key, *(f"{times[m]/1e6:.3f}" for m in METHODS)])
            compare = [("eager", "lazy"), (direct, "lazy"), (direct, "helper"), (direct, "native")]
            entries = []
            for control, name in compare:
                n = sum(y < x for x, y in zip(values[control], values[name], strict=True))
                entries.append(f'{times[control]/times[name]:.3f}× · {n}/{ROUNDS}')
            wins.append([*key, direct.title(), *entries])
    previous.table(["CPython", "Passes", *(m.title() for m in METHODS)], rows)
    previous.table(["CPython", "Passes", "Direct", "Eager / Lazy", "Direct / Lazy",
                    "Direct / Helper", "Direct / Native"], wins)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--out", type=Path)
    actions.add_argument("--report", action="store_true")
    args = parser.parse_args()
    if args.out:
        if args.out.exists():
            parser.error("choose a new output file")
        record = collect()
        with args.out.open("xb") as output:
            output.write(packed(record) + b"\n")
    else:
        report()
