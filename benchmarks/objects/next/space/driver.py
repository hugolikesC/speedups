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
                answers_sha256=[digest(a) for a in answers])


def sizes(data):
    return (sum(map(sys.getsizeof, data)), sum(sys.getsizeof(v) for v in data.values()
                                               if type(v) is str))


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
                key_growth=new_keys - keys, value_growth=new_values - values)


def drop_trace(make, params, expected):
    live = array("q", [0]) * len(DROP)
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
        live[3], peak = memory()
        check(answer, expected)
        del answer, data
        live[4] = memory()[0]
        del writer
        live[5] = memory()[0]
        gc.collect()
        live[6] = memory()[0]
    finally:
        tracemalloc.stop()
    return dict(drop_live=dict(zip(DROP, live)), drop_peak=peak)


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
