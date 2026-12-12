"""Fresh-process transfer test on four published dashboard histories."""

import argparse
from hashlib import sha256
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
ROOT = HERE.parents[3]
NATIVE = HERE.parent / "native"
WORKLOAD = HERE.parents[1] / "package" / "real" / "workload.py"
FIXED = ROOT / "speedups" / "fixed.py"
PINS = {
    WORKLOAD: "94044793478f94dc7fdeb8a2adee8a1399f40cb7ed911da00d532e6ca9729b38",
    NATIVE / "build.py": "4f3a7c377f96fd0a1fdabcfdd43c69992dc2a57bda380a1dd7f59a1d7ee05b12",
    NATIVE / "rows.c": "2d19ac38428d860c4005cbb0317197750478818f99ee4e3d9134d4227ccae7cd",
    FIXED: "7fcef0c005ab222c67aa41859db30ab4b62aea40c92f5ab08bb38af5b7a2d761",
}
PROJECTS = ("requests", "flask", "pytest", "speedups")
METHODS = ("json", "layout", "package", "native")
ORDERS = ("0132", "1203", "2310", "2103", "1320", "3021", "0231", "3012")
PYTHON = (sys.executable, "-I", "-B", "-S")


# Keep reporting, hashing, subprocess management and building out of the worker.
WORKER = r'''import json
import sys


method, count, source, modules = sys.argv[1:]
if method == "package":
    sys.path.insert(0, modules)
    from speedups import FixedRows

    def bind(names):
        return FixedRows(names).encode

elif method == "native":
    sys.path.insert(0, modules)
    from _fastrows import make

    def bind(names):
        return make(names).encode

elif method == "json":
    from operator import itemgetter

    def bind(names):
        gather = itemgetter(*sorted(range(len(names)), key=names.__getitem__))
        labels = gather(names)
        dump = json.JSONEncoder(ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode

        def send(values):
            pairs = list(zip(labels, gather(values)))
            return (dump(pairs) + "\n").encode("ascii")

        return send

elif method == "layout":
    from json.encoder import encode_basestring_ascii as quote
    from operator import itemgetter

    def bind(names):
        gather = itemgetter(*sorted(range(len(names)), key=names.__getitem__))
        parts = [""] * (2 * len(names) + 1)
        for i, name in enumerate(gather(names)):
            parts[2 * i] = ("],[" if i else "[[") + quote(name) + ","
        parts[-1] = "]]\n"

        def send(values):
            parts[1::2] = [
                str(v) if type(v) is int else "null" if v is None else quote(v)
                for v in gather(values)
            ]
            return "".join(parts).encode("ascii")

        return send

else:
    raise ValueError("unknown method")


def main():
    with open(source, "rb") as stream:
        projects = [(tuple(k), [tuple(row) for row in rows]) for k, rows in json.load(stream)]
    write = sys.stdout.buffer.write
    for _ in range(int(count)):
        for names, rows in projects:
            send = bind(names)
            for row in rows:
                write(send(row))
            del send
    sys.stdout.buffer.flush()


main()
'''

PROBE = r'''import json
import sys
from time import perf_counter_ns

sys.path.insert(0, sys.argv[1])
start = perf_counter_ns()
from _fastrows import make
print(perf_counter_ns() - start)
'''


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def packed(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"),
                      sort_keys=True, allow_nan=False).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def sources():
    pins = {file: digest(file.read_bytes().replace(b"\r\n", b"\n")) for file in PINS}
    require(pins == PINS, "unexpected input module, builder, package writer or C source")
    for name in ("trial.py", "PLAN.md"):
        pins[HERE / name] = digest((HERE / name).read_bytes().replace(b"\r\n", b"\n"))
    return {k.relative_to(ROOT).as_posix(): v for k, v in pins.items()}


def prepare():
    available = runpy.run_path(str(WORKLOAD))["cases"]()
    streams = [available[p + "_history"] for p in PROJECTS]
    prepared = packed(streams)
    require(digest(prepared) == "7f6bb2a6e2cadac1530dc2673cf330d594f9b88d62b77b9540d4c4bcf802759c",
            "wrong prepared input")
    expected = bytearray()
    for project, (labels, rows) in zip(PROJECTS, streams, strict=True):
        require(len(labels) == 145 and len(rows) == 16, "unexpected shape")
        for row in rows:
            require(row[0] == project, "project order")
            pairs = sorted(zip(labels, row, strict=True))
            expected.extend(packed(pairs))
            expected.append(10)
    require(digest(expected) == "6cd197d1c20f5310e843217cfda97750c4fd855e735a596735a761c7e64e2229",
            "wrong complete response stream")
    return prepared, bytes(expected)


def passes(mode):
    return (1, 2) if mode == "quick" else (1, 32)


def schedule(mode):
    short, long = passes(mode)
    orders = (ORDERS[-1], *ORDERS[:1 if mode == "quick" else 8])
    for r, order in enumerate(orders):
        for count in ((long, short) if r % 2 else (short, long)):
            for i in order:
                yield r, count, METHODS[(int(i) + (count == long)) % len(METHODS)]


def snapshot(folder):
    """Freeze importable Python sources and exclude any checkout bytecode."""
    package = folder / "speedups"
    package.mkdir()
    copied = {}
    for source in sorted(FIXED.parent.glob("*.py")):
        raw = source.read_bytes()
        (package / source.name).write_bytes(raw)
        copied[source.name] = digest(raw)
    require(copied["fixed.py"] == PINS[FIXED], "writer changed while preparing")
    return copied


def build_once(folder):
    build = runpy.run_path(str(NATIVE / "build.py"))["build"]
    start = perf_counter_ns()
    path = build(folder)
    build_ns = perf_counter_ns() - start
    # This is the first import of the new file. Its own fresh interpreter
    # reports only the import statement. Each scored child imports it again.
    load_ns = int(subprocess.check_output([*PYTHON, "-c", PROBE, str(folder)], cwd=folder))
    return dict(build_ns=build_ns, load_ns=load_ns, bytes=path.stat().st_size,
                sha256=digest(path.read_bytes()))


def sample(folder, r, count, method, expected):
    modules = folder / "native" if method == "native" else folder
    command = [*PYTHON, "worker.py", method, str(count), "input.json", str(modules)]
    output = folder / "replies.jsonl"
    with output.open("wb", buffering=0) as destination:
        start = perf_counter_ns()
        subprocess.run(command, cwd=folder, stdout=destination,
                       stdin=subprocess.DEVNULL, check=True)
        elapsed = perf_counter_ns() - start

    # Compare every byte and reject any suffix before accepting a measurement.
    h = sha256()
    with output.open("rb") as stream:
        for _ in range(count):
            chunk = stream.read(len(expected))
            require(chunk == expected, (r, count, method, "wrong reply"))
            h.update(chunk)
        require(not stream.read(1), "extra reply bytes")
    return dict(round=r, passes=count, method=method, ns=elapsed,
                bytes=output.stat().st_size, sha256=h.hexdigest())


def design(mode, prepared, expected):
    return dict(mode=mode, projects=list(PROJECTS), methods=list(METHODS),
                rounds=1 if mode == "quick" else 8, passes=list(passes(mode)),
                columns=145, replies_per_pass=64, bytes_per_pass=len(expected),
                output_sha256=digest(expected), input_bytes=len(prepared),
                input_sha256=digest(prepared))


def collect(mode):
    pins = sources()
    prepared, expected = prepare()
    record = dict(schema="row-startup-v1", design=design(mode, prepared, expected),
                  sources=pins, host=dict(python=platform.python_version(),
                                          system=platform.system(), machine=platform.machine()))
    with TemporaryDirectory() as directory:
        folder = Path(directory).resolve()
        record["package_files"] = snapshot(folder)
        (folder / "worker.py").write_text(WORKER, encoding="utf-8")
        (folder / "input.json").write_bytes(prepared)
        record["extension"] = build_once(folder / "native")
        record["samples"] = [sample(folder, r, count, method, expected)
                             for r, count, method in schedule(mode)]
        require((folder / "input.json").read_bytes() == prepared, "altered worker input")
    record["sha256"] = digest(packed(record))
    verify(record)
    return record


def is_hash(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None


def positive(value):
    return type(value) is int and value > 0


def verify(data):
    require(set(data) == {"schema", "sources", "design", "host", "package_files",
                          "extension", "samples", "sha256"}, "record fields")
    body = {k: v for k, v in data.items() if k != "sha256"}
    require(data["sha256"] == digest(packed(body)), "record checksum")
    require(data["schema"] == "row-startup-v1" and data["sources"] == sources(), "source pins")
    mode = data["design"]["mode"]
    require(mode in ("quick", "full"), "unknown mode")
    prepared, expected = prepare()
    require(packed(data["design"]) == packed(design(mode, prepared, expected)), "design")
    host = data["host"]
    require(set(host) == {"python", "system", "machine"}
            and host["system"] in ("Darwin", "Linux")
            and re.fullmatch(r"3\.\d+\.\d+[\w.]*", host["python"])
            and re.fullmatch(r"[\w.-]+", host["machine"]), "host")
    files = data["package_files"]
    require(files.get("fixed.py") == PINS[FIXED] and "__init__.py" in files
            and all(re.fullmatch(r"\w+\.py", k) and is_hash(v) for k, v in files.items()),
            "historical package metadata")
    ext = data["extension"]
    require(set(ext) == {"sha256", "bytes", "build_ns", "load_ns"} and is_hash(ext["sha256"])
            and all(positive(ext[k]) for k in ("build_ns", "load_ns", "bytes")), "extension")
    checks = {}
    for count in passes(mode):
        h = sha256()
        for _ in range(count):
            h.update(expected)
        checks[count] = h.hexdigest()
    for entry, (r, count, method) in zip(data["samples"], schedule(mode), strict=True):
        require(positive(entry["ns"]), "process clock")
        goal = dict(round=r, passes=count, method=method, ns=entry["ns"],
                    bytes=len(expected) * count, sha256=checks[count])
        require(packed(entry) == packed(goal), "order or output")


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def read(path):
    record = json.loads(path.read_bytes(), object_pairs_hook=unique)
    verify(record)
    return record


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|---|" + "---:|" * (len(header) - 1))
    for row in rows:
        require(len(row) == len(header), "table shape")
        print("| " + " | ".join(row) + " |")
    print()


def report(records):
    require(len({x["design"]["mode"] for x in records}) == 1, "mixed full and smoke records")
    spec = records[0]["design"]
    rounds = spec["rounds"]
    print("# Fresh-process dashboard export" + (" · smoke test" if rounds == 1 else "") + "\n")
    print(f"Each child reads the same {spec['input_bytes']:,}-byte prepared file once. "
          "Every pass creates four fresh writers or layouts and writes 64 full JSON lines. "
          "Median elapsed milliseconds include process startup, imports, input, conversion, "
          f"output and shutdown. Each cell uses {rounds} scored process runs after one "
          "excluded warmup. Filesystem caches can be warm.\n")
    print("JSON and layout receive valid values. Package calls the checked writer through "
          "the speedups package with its eager imports. Native imports the prebuilt "
          "extension directly and checks every call. The package's optional loader is "
          "outside this comparison.\n")
    summary, setup = [], []
    for record in records:
        host, ext = record["host"], record["extension"]
        version = host["python"]
        setup.append([version, host["system"], host["machine"],
                      f"{ext['build_ns']/1e6:.3f}", f"{ext['load_ns']/1000:.1f}"])
        for count in spec["passes"]:
            samples = [x for x in record["samples"] if x["round"] and x["passes"] == count]
            values = {m: [s["ns"] for s in samples if s["method"] == m] for m in METHODS}
            times = {m: median(v) for m, v in values.items()}
            direct = min(("json", "layout"), key=times.get)
            wins = sum(a < b for a, b in zip(values["native"], values[direct], strict=True))
            summary.append([version, str(count), f"{spec['bytes_per_pass']*count:,}",
                            *(f"{times[m]/1e6:.3f}" for m in METHODS),
                            f"{times[direct]/times['native']:.3f}×",
                            f"{times['package']/times['native']:.3f}×",
                            f"{wins}/{rounds}"])
    table(["CPython", "Passes", "Output bytes", "JSON", "Layout", "Package", "Native",
           "Direct / native", "Package / native", "Native wins"], summary)
    print("Direct selects the lower median of JSON and layout once per row. Wins count "
          "strictly faster native runs against that fixed control in matched rounds. "
          "Ratios above 1× favor native.\n")
    print("## One-time observations\n")
    print("Build is one call to the local extension builder. First import covers only "
          "the direct extension import in a separate fresh interpreter with JSON loaded. "
          "Each measured process pays its own imports. See the [plan](PLAN.md) for scope.\n")
    table(["CPython", "OS", "Machine", "Build ms", "First import µs"], setup)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="build once and write a new record")
    action.add_argument("--verify", type=Path, help="check a recording offline")
    action.add_argument("--report", type=Path, nargs="+", help="verify and print Markdown")
    parser.add_argument("--quick", action="store_true", help="reduced smoke run with --out")
    args = parser.parse_args()
    if args.quick and not args.out:
        parser.error("--quick requires --out")
    if args.report:
        report([read(path) for path in args.report])
    elif args.verify:
        data = read(args.verify)
        print(f"Verified {data['design']['mode']} record with {len(data['samples'])} samples.")
    else:
        if args.out.exists():
            parser.error("--out needs a new path")
        data = collect("quick" if args.quick else "full")
        with args.out.open("xb") as stream:
            stream.write(packed(data) + b"\n")
        print(f"Saved and verified {data['design']['mode']} record.")


if __name__ == "__main__":
    main()
