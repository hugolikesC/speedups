"""Measure and check CPython allocations for five flat UTF-8 object writers."""

import argparse
from array import array
import gc
from hashlib import sha256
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
BASE = HERE.parents[1]
METHODS = {"A": "A", "B": "B", "Reuse": "reuse", "Strings": "strings", "Joint": "joint"}
SCHEMA = "object-space-v1"
STAGES = ("baseline", "writer", "first_reply", "first_live", "repeat_reply", "repeat_live",
          "edit_reply", "edit_live", "tiny_reply", "tiny_live", "cleared", "released")
PEAKS = ("first", "repeat", "edit", "tiny")
DROP = ("baseline", "writer", "inputs", "reply", "caller_gone", "writer_gone", "after_gc")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def packed(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


def digest(data):
    return sha256(data).hexdigest()


def checksum(data):
    return digest(json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")).encode())


def sources():
    names = ["next/space/driver.py", "next/space/PLAN.md", "build.py"]
    names += [name + "/objects.c" for name in METHODS.values()]
    return {name: digest((BASE / name).read_bytes()) for name in names}


def design(quick):
    small, many, length = (48, 192, 2048) if quick else (256, 4096, 65536)
    yield "tiny", 8, 12
    yield "medium", small, 48
    yield "many", many, 12
    yield "short-keys", small, 12
    yield "short-values", small, 12
    for kind in ("plain", "early", "late", "dense", "unicode", "unicode-early", "unicode-dense"):
        yield kind, 4, length


def record(kind, count, length):
    # Build every measured string afresh. No encoding or JSON work here.
    patterns = {"dense": 'x\0"\\\n', "unicode": "Δ界📦", "unicode-early": "Δ界📦",
                "unicode-dense": 'Δ界📦\0"\\\n', "short-values": "δ"}
    pattern = patterns.get(kind, "x")
    leading = "\n" if kind in ("early", "unicode-early") else ""
    trailing = "\n" if kind == "late" else ""
    size = length - 4 - len(leading) - len(trailing)
    body = (pattern * (size // len(pattern) + 1))[:size]
    data = {"revision": 1}
    for i in range(count):
        code = f"{i:04d}"
        name = ("传感器标号-" if kind == "short-keys" else "field-") + code
        data[name] = leading + body + code + trailing
    return data


def references(params):
    data = record(*params)
    first = packed(data)
    data["revision"] = 2
    updated = packed(data)
    tiny = packed({"revision": 3})
    return first, updated, tiny


def metadata(params, answers):
    name, count, length = params
    return dict(case=name, fields=count, chars=length, output_bytes=len(answers[0]),
                edit_bytes=len(answers[1]), tiny_bytes=len(answers[2]),
                answers_sha256=[digest(a) for a in answers])


def sizes(data):
    keys = sum(map(sys.getsizeof, data))
    values = sum(sys.getsizeof(v) for v in data.values() if type(v) is str)
    return keys, values


def check(actual, expected):
    require(type(actual) is bytes and actual == expected, "wrong output bytes")


def keep_trace(make, params, answers):
    first, updated, tiny = answers
    data = record(*params)
    small = {"revision": 3}
    keys, values = sizes(data)
    live = array("q", [0]) * len(STAGES)
    peaks = array("q", [0]) * len(PEAKS)
    memory, reset = tracemalloc.get_traced_memory, tracemalloc.reset_peak
    gc.collect()
    tracemalloc.start(1)
    try:
        # Keep no Python integer records live between samples.
        live[0] = memory()[0]
        writer = make()
        live[1] = memory()[0]

        reset()
        answer = writer.encode(data)
        live[2], peaks[0] = memory()
        check(answer, first)
        del answer
        live[3] = memory()[0]

        reset()
        answer = writer.encode(data)
        live[4], peaks[1] = memory()
        check(answer, first)
        del answer
        live[5] = memory()[0]

        data["revision"] = 2
        reset()
        answer = writer.encode(data)
        live[6], peaks[2] = memory()
        check(answer, updated)
        del answer
        live[7] = memory()[0]

        reset()
        answer = writer.encode(small)
        live[8], peaks[3] = memory()
        check(answer, tiny)
        del answer
        live[9] = memory()[0]
        writer.clear()
        live[10] = memory()[0]
        del writer
        live[11] = memory()[0]
    finally:
        tracemalloc.stop()
    new_keys, new_values = sizes(data)
    return dict(live=dict(zip(STAGES, live)), peaks=dict(zip(PEAKS, peaks)),
                key_before=keys, value_before=values, key_after=new_keys, value_after=new_values,
                key_growth=new_keys - keys, value_growth=new_values - values)


def drop_trace(make, params, expected):
    live = array("q", [0]) * len(DROP)
    peak = array("q", [0])
    memory = tracemalloc.get_traced_memory
    gc.collect()
    tracemalloc.start(1)
    try:
        live[0] = memory()[0]
        writer = make()
        live[1] = memory()[0]
        data = record(*params)
        live[2] = memory()[0]
        answer = writer.encode(data)
        live[3], peak[0] = memory()
        check(answer, expected)
        del answer, data
        live[4] = memory()[0]
        del writer
        live[5] = memory()[0]
        gc.collect()
        live[6] = memory()[0]
    finally:
        tracemalloc.stop()
    return dict(drop_live=dict(zip(DROP, live)), drop_peak=peak[0])


def load(name, path):
    spec = util.spec_from_file_location(name, path)
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build(root, method):
    library = root / method
    source = library / "A"
    source.mkdir(parents=True)
    script = library / "build.py"
    script.write_bytes((BASE / "build.py").read_bytes())
    (source / "objects.c").write_bytes((BASE / METHODS[method] / "objects.c").read_bytes())
    return load("_build_" + method, script).build("A", library / "out")


def worker(binary, quick):
    require(not tracemalloc.is_tracing(), "run without a pre-existing trace")
    make = load("_fastobjects", binary).make
    gc.disable()
    cases = []
    for params in design(quick):
        answers = references(params)
        case = metadata(params, answers)
        case.update(keep_trace(make, params, answers))
        case.update(drop_trace(make, params, answers[0]))
        cases.append(case)
        del answers
    return dict(binary_sha256=digest(binary.read_bytes()), cases=cases)


def measure(quick):
    require(sys.implementation.name == "cpython", "requires CPython")
    result = dict(schema=SCHEMA, mode="quick" if quick else "full",
                  python=platform.python_version(), system=platform.system(),
                  machine=platform.machine(), pointer_bytes=struct.calcsize("P"),
                  sources=sources(), methods={})
    with TemporaryDirectory() as tmp:
        for method in METHODS:
            binary = build(Path(tmp), method)
            expected = digest(binary.read_bytes())
            cmd = [sys.executable, "-I", "-B", "-S", "-bb", str(HERE / "driver.py"),
                   "--worker", str(binary)]
            if quick:
                cmd.append("--quick")
            stats = json.loads(subprocess.check_output(cmd))
            require(stats["binary_sha256"] == expected, "binary changed")
            result["methods"][method] = stats
    result["sha256"] = checksum(result)
    return result


def natural(value):
    return type(value) is int and value >= 0


def dimensions(obj, names, label):
    require(type(obj) is dict and set(obj) == set(names), f"invalid fields in {label}")


def validate_case(row, reference, label):
    dimensions(row, (*reference, "live", "peaks", "key_before", "key_after", "key_growth",
                     "value_before", "value_after", "value_growth",
                     "drop_live", "drop_peak"), label)
    for key, value in reference.items():
        require(type(row[key]) is type(value) and row[key] == value, f"{label} {key}")
    for key, names in (("live", STAGES), ("peaks", PEAKS), ("drop_live", DROP)):
        dimensions(row[key], names, f"{label} {key}")
        require(all(map(natural, row[key].values())), f"{label} {key} bytes")
    for kind in ("key", "value"):
        before, after, growth = (row[f"{kind}_{k}"] for k in ("before", "after", "growth"))
        require(all(map(natural, (before, after, growth))) and after - before == growth,
                f"{label} {kind} sizes")
    for step in PEAKS:
        require(row["peaks"][step] >= row["live"][step + "_reply"], f"{label} {step} peak")
    require(natural(row["drop_peak"]) and
            row["drop_peak"] >= max(row["drop_live"][k] for k in DROP[:4]),
            f"{label} second trace peak")


def validate(data):
    dimensions(data, ("schema", "mode", "python", "system", "machine", "pointer_bytes",
                      "sources", "methods", "sha256"), "record")
    require(data["schema"] == SCHEMA and data["mode"] in ("quick", "full"), "record format")
    unsigned = {k: v for k, v in data.items() if k != "sha256"}
    require(data["sha256"] == checksum(unsigned), "record checksum mismatch")
    require(data["sources"] == sources(), "checkout does not match recorded sources")
    require(all(type(data[k]) is str and data[k] and data[k].isprintable()
                for k in ("python", "system", "machine")), "platform description")
    require(type(data["pointer_bytes"]) is int and data["pointer_bytes"] in (4, 8), "pointer width")
    dimensions(data["methods"], METHODS, "method inventory")
    specs = [metadata(p, references(p)) for p in design(data["mode"] == "quick")]
    seen, initial = set(), {}
    for method in METHODS:
        result = data["methods"][method]
        dimensions(result, ("binary_sha256", "cases"), method)
        token = result["binary_sha256"]
        require(type(token) is str and len(token) == 64 and token not in seen and
                all(c in "0123456789abcdef" for c in token), f"{method} binary fingerprint")
        seen.add(token)
        rows = result["cases"]
        require(type(rows) is list and len(rows) == len(specs), f"{method} case count")
        for row, spec in zip(rows, specs):
            validate_case(row, spec, f"{method} {spec['case']}")
            sizes_before = row["key_before"], row["value_before"]
            require(initial.setdefault(spec["case"], sizes_before) == sizes_before,
                    f"{method} {spec['case']} different input sizes")
    return data


def line(*items):
    return "| " + " | ".join(map(str, items)) + " |"


def report(data):
    """Render an already verified record in a fixed method and case order."""
    groups = list(zip(*(data["methods"][m]["cases"] for m in METHODS)))
    lines = ["# Compact UTF-8 object allocations", "",
             f"{data['mode'].capitalize()} matrix on CPython {data['python']}, "
             f"{data['system']} {data['machine']}, {8 * data['pointer_bytes']}-bit pointers.",
             "", f"Record SHA-256 is `{data['sha256']}`.", ""]
    if data["mode"] == "quick":
        lines += ["Smoke run with reduced field counts and string lengths.", ""]
    lines += ["All memory figures are bytes. Each record has the listed text fields and "
              "one integer revision. The Characters column counts code points per text value. "
              "JSON is the length of the first compact UTF-8 reply.", "",
              "## Peak on the first encode", "",
              line("Case", "Fields", "Characters", "JSON", *METHODS),
              line("---", *(["---:"] * (3 + len(METHODS))))]
    for rows in groups:
        row = rows[0]
        lines.append(line(row["case"], row["fields"], f"{row['chars']:,}",
                          f"{row['output_bytes']:,}", *(f"{r['peaks']['first']:,}" for r in rows)))

    def table(title, text, cell):
        lines.extend(["", f"## {title}", "", text, "", line("Case", *METHODS),
                      line("---", *(["---:"] * len(METHODS)))])
        for rows in groups:
            lines.append(line(rows[0]["case"], *(cell(r) for r in rows)))

    table("Peak above the first reply checkpoint",
          "First peak minus live bytes at return. Temporary allocations can contribute "
          "here. A zero does not rule out scratch storage retained by the writer.",
          lambda r: f"{r['peaks']['first'] - r['live']['first_reply']:,}")
    table("Repeat and edit peaks",
          "Each cell gives the absolute traced peak on an unchanged repeat / after "
          "changing only the revision. Each call starts a new peak interval.",
          lambda r: f"{r['peaks']['repeat']:,} / {r['peaks']['edit']:,}")
    table("Live differences against the cleared writer",
          "Each cell shows bytes after dropping the first reply / after dropping the "
          "one-field reply, each less the cleared checkpoint. The original input stays "
          "alive. Caches and overhead can contribute alongside reusable scratch.",
          lambda r: f"{r['live']['first_live'] - r['live']['cleared']:,} / "
                    f"{r['live']['tiny_live'] - r['live']['cleared']:,}")
    table("Shallow growth of the original strings",
          "Each cell gives key / value growth after releasing the writer. CPython can "
          "keep a UTF-8 view on caller-owned strings. Do not add these counts to the traces.",
          lambda r: f"{r['key_growth']:,} / {r['value_growth']:,}")
    table("Caller drops both input and reply",
          "This separate trace includes input construction. The writer is still live "
          "at the checkpoint and has received no clear call.",
          lambda r: f"{r['drop_live']['caller_gone']:,}")
    lines += ["", "## Cleanup", "",
              "Largest live counts at each checkpoint. Maxima may come from different cases. "
              "Trace 1 keeps the input and clears the writer first. Trace 2 drops the caller's "
              "references and releases the writer directly.", "",
              line("Method", "1 cleared", "1 released", "2 released", "2 after collection"),
              line("---", "---:", "---:", "---:", "---:")]
    for method in METHODS:
        rows = data["methods"][method]["cases"]
        marks = (("live", "cleared"), ("live", "released"),
                 ("drop_live", "writer_gone"), ("drop_live", "after_gc"))
        lines.append(line(method, *(f"{max(r[k][s] for r in rows):,}" for k, s in marks)))
    lines += ["", "CPython tracing can miss stack buffers, untraced native allocations "
              "and allocator slack. Small residual counts can be bookkeeping. "
              "These readings cannot establish RSS, exact scratch capacities, leaks or speed."]
    return "\n".join(lines) + "\n"


def unique(items):
    mapping = dict(items)
    require(len(items) == len(mapping), "duplicate keys in JSON record")
    return mapping


def read(path):
    return validate(json.loads(path.read_bytes(), object_pairs_hook=unique))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--measure", type=Path, metavar="NEWFILE", help="build and trace all methods")
    modes.add_argument("--verify", type=Path, metavar="FILE", help="verify a saved record offline")
    modes.add_argument("--report", type=Path, metavar="FILE", help="verify and print Markdown")
    modes.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--quick", action="store_true", help="collect or require a smoke record")
    args = parser.parse_args()
    try:
        if args.worker:
            sys.stdout.buffer.write(packed(worker(args.worker, args.quick)) + b"\n")
            return
        if args.measure:
            require(not args.measure.exists(), "choose a fresh output path")
            data = validate(measure(args.quick))
            with args.measure.open("xb") as stream:
                stream.write(packed(data) + b"\n")
        else:
            data = read(args.verify or args.report)
            require(not args.quick or data["mode"] == "quick", "expected a smoke record")
        if args.report:
            sys.stdout.write(report(data))
        else:
            print(f"Verified {data['mode']} record {data['sha256']}")
    except (OSError, TypeError, ValueError, RuntimeError, ImportError,
            subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
