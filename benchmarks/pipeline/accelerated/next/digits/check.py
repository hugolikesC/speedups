"""Build the local extension in temporary storage and check exact replies."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
from random import Random
import shlex
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
LIMIT = 10**18


def build(source, folder, label):
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10)
            or sysconfig.get_config_var("Py_GIL_DISABLED") in (1, "1")):
        raise RuntimeError("use GIL-enabled CPython 3.10+")
    work = Path(folder).resolve() / label
    work.mkdir()
    target = work / ("_fastrows" + sysconfig.get_config_var("EXT_SUFFIX"))
    cc = shlex.split(os.environ.get("CC") or sysconfig.get_config_var("CC") or "cc")
    flags = ["-O3", "-DNDEBUG", "-std=c11", "-fPIC", "-Wall", "-Wextra"]
    for path in sorted({sysconfig.get_path("include"), sysconfig.get_path("platinclude")}):
        flags += ["-I", path]
    if sys.platform == "darwin":
        sdk = os.environ.get("SDKROOT") or subprocess.check_output(
            ["xcrun", "--show-sdk-path"], text=True).strip()
        flags += ["-isysroot", sdk, "-bundle", "-undefined", "dynamic_lookup"]
    elif sys.platform.startswith("linux"):
        flags += ["-shared"]
    else:
        raise RuntimeError("build helper supports macOS and Linux")
    subprocess.run([*cc, *flags, str(Path(source).resolve()), "-o", target],
                   cwd=work, env=dict(os.environ, TMPDIR=str(work)), check=True)
    spec = importlib.util.spec_from_file_location(label + "._fastrows", target)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.make


def oracle(names, values):
    pairs = sorted(zip(names, values, strict=True))
    text = json.dumps(pairs, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return text.encode("ascii") + b"\n"


def reject(error, function, value):
    try:
        function(value)
    except error:
        return
    raise AssertionError(("missing", error.__name__))


def exercise(make):
    rng = Random(836521)
    retained = []
    count = 0

    def check(values):
        nonlocal count
        output = writer.encode(values)
        expected = oracle(names, values)
        if type(output) is not bytes or output != expected:
            raise AssertionError(("wrong reply", count, output[:150], expected[:150]))
        if count % 31 == 0:
            retained.append((output, expected))
        count += 1

    # Numeric crossings, including interior zero pairs and both signs.
    numbers = list(range(-10000, 10001))
    for exponent in range(1, 19):
        for delta in (-101, -99, -10, -2, -1, 0, 1, 2, 10, 99, 101):
            v = 10**exponent + delta
            if abs(v) <= LIMIT:
                numbers.extend((v, -v))
    numbers.extend(rng.randrange(-LIMIT, LIMIT + 1) for _ in range(8192))
    for width in (0, 1, 13, 257, 1024):
        names = tuple(f"{i:05d}" for i in rng.sample(range(width), width))
        writer = make(names)
        for row in range(18):
            check(tuple((i + row) % 10 for i in range(width)))
            check(tuple(100 + (i + row) % 899 for i in range(width)))
        if width == 257:
            for start in range(0, len(numbers), width):
                check(tuple(numbers[(start + j) % len(numbers)] for j in range(width)))
        values = [None] * width
        for frame in range(90):
            for index in rng.sample(range(width), min(width, (0, 1, 7, width)[frame % 4])):
                values[index] = rng.choice((None, "é\t", "\ud800", "ok", rng.choice(numbers)))
            if frame % 17 == 0:
                writer.clear()
            check(tuple(values))
        writer.clear()

    # Total length remains constant during the first width exchange.
    names = ("b", "a", "d", "c")
    writer = make(names)
    for row in ((9, 10, -9, -10), (10, 9, -10, -9), (-1, -2, 11, 99),
                (-2, -1, 13, 10), (1000, -200, 3333, 4444), (None, "ok", 3333, "xy"),
                (1000, -200, None, 4444), (1001, -201, 3333, 4445)):
        check(row)

    class FakeInt(int):
        def __eq__(self, other):
            raise AssertionError("subclass comparison")

        def __index__(self):
            raise AssertionError("subclass conversion")

    class FakeTuple(tuple):
        pass

    valid = (1, 0, -1, LIMIT)
    check(valid)
    reject(TypeError, writer.encode, FakeTuple(valid))
    reject(ValueError, writer.encode, valid[:3])
    reject(ValueError, make, ("same", "same"))
    for bad in (True, False, FakeInt(1), 1.0, b"1", [], LIMIT + 1, -LIMIT - 1,
                2**63, -2**63, 2**64 + 1, 2**65536 + 1, -(2**65536 + 1)):
        error = ValueError if type(bad) is int else TypeError
        for i in range(4):
            row = ["changed", 98765, 4321, -99]
            row[i] = bad
            reject(error, writer.encode, tuple(row))
            check(valid)
            check((1, 0, -2, LIMIT))
            check(valid)
    # On failure in the last sorted slot "d", earlier staged integers
    # must not reach the metadata. Replay them in fresh objects.
    check((11111, 22222, 33333, 44444))
    reject(TypeError, writer.encode, (88888, 99999, False, 77777))
    changed = tuple(int(s) for s in ("88888", "99999", "33333", "77777"))
    check(changed)
    check(tuple(int(str(n)) for n in changed))
    check(("xy", None, 33333, "ab"))
    check((1000, 2222, 33333, 4567))
    check(("xy", None, 33333, "ab"))
    check((1000, 2222, 33333, 4567))
    writer.clear()
    check((None, -LIMIT, LIMIT, 0))
    del writer
    if any(out != expected for out, expected in retained):
        raise AssertionError("modified old reply")
    return count


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        make = build(HERE / "rows.c", temp, "digits")
        print(exercise(make), "exact replies and rejection checks passed")
