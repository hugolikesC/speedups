"""Exercise the packet, Unicode and bulk paths of one trusted _fastobjects build."""

from importlib.machinery import ExtensionFileLoader
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from random import Random
import sys


LOW = -(1 << 63)
HIGH = (1 << 63) - 1
MARKS = ('"', "\\", "\0", "\n", "\x1f", "\x7f", "é", "界", "🌊")


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def reference(record):
    return json.dumps(record, allow_nan=False, ensure_ascii=False, separators=(",", ":")).encode()


def check(make):
    writer = make()
    held = []
    calls = errors = 0

    def match(record, keep=False):
        nonlocal calls
        before = tuple((id(k), id(v)) for k, v in record.items())
        got = writer.encode(record)
        require(tuple((id(k), id(v)) for k, v in record.items()) == before, "mutated input")
        want = reference(record)
        require(type(got) is bytes and got == want,
                ("wrong reply", calls, len(got), got[:80], len(want), want[:80]))
        calls += 1
        if keep:
            held.append((got, want))

    def fail(record, error, exact=False):
        nonlocal errors
        try:
            writer.encode(record)
        except error as exc:
            require(not exact or type(exc) is error, ("wrong error", type(exc)))
            errors += 1
        else:
            raise AssertionError("accepted invalid input")
        match({"recovered": "\t\0", "": -1, "🚀": 2})

    match({}, True)
    # Exercise all Latin-1 packets and literal UTF-8 continuation bytes.
    for c in map(chr, range(256)):
        match({c: c, "ž" + c: c + "😁", c + "\n": "\0" + c + "ÿ"})
        match({c * 17: "x" * 31 + c + '"' + c * 14})
    for a in map(chr, range(128)):
        match({a + chr(i): chr(i) + a + "\0" for i in range(128)})

    # Move a special character through every position near the fast-path cuts.
    for n in (*range(1, 69), 95, 96, 97, 127, 128, 129):
        for pos in range(n):
            keys = ["b" * pos + c + "a" * (n - pos - 1) for c in MARKS]
            match(dict(zip(keys, reversed(keys))))
        for marker in MARKS:
            s = marker + "x" * (n - 1)
            match({s: s, s + "\0": s + "\r", "tail": LOW}, keep=n in (8, 16))

    # Consume nearly all of the scratch space. Alternate dense expansions,
    # plain runs, and the largest scalar that can follow a tiny quoted key.
    for cap in (2048, 4096, 8192, 16384):
        for left in range(-3, 132):
            pad = "p" * (cap - left)
            match({pad: LOW, "\0": LOW, 'a"\\': HIGH, "\\": True})
            match({"k": pad, "": "\0\0\0", "\0\0\0": LOW, "tail": False})
            match({pad + "\0": "\0" * 16, "é" * 8: "é" * 16, "": None})
        match({"x": "\x01" * cap, "\x02" * cap: LOW, "end": "tail"}, True)

    # Ensure every combination of one escaped word, zero or more plain
    # blocks and a final escaped byte leaves a correct next write position.
    for length in range(257):
        run = ('"\\\x08\x0b\x1e' + "X" * length + "\0") * 7
        match({run: run + "é", "🚀" + run: "🇳🇿" + run, "final": LOW})
    rng = Random(610371)
    pool = ('abc"\\\0 \t\b\f\n\r\x1f\x7f\u0080ßé\u07ff\u0800\u2028\ud7ff\ue000'
            '\uffff\U00010000⚙️😁\U0010ffff')
    record = {}
    for i in range(500):
        word = "".join(rng.choices(pool, k=rng.randrange(250)))
        key = str(i % 23)
        record.pop(key, None)
        record[key] = word
        match(record, keep=i % 51 == 0)
        if i % 23 == 0:
            require(writer.clear() is None, "clear")
            match(record)

    for n in (1, 2, 7, 8, 9, 15, 16, 17, 31, 32, 33, 257):
        for i in {0, n // 2, n - 1}:
            for invalid in ("\ud800", "\udfff", "\ud83d\ude00"):
                s = "é" * i + invalid + "🚀" * (n - i - 1)
                # Short compact failures in A raise ValueError directly.
                fail({"lead": "\0" * 1025, s: True}, ValueError, len(s) <= 16)
                fail({"lead": "\0" * 1025, "bad": s}, ValueError, len(s) <= 16)
    for bad in (LOW - 1, HIGH + 1, 1 << 200):
        fail({"lead": "é" * 2048, "bad": bad}, ValueError)
    for bad in ([], 1.0, b"x", bytearray(), {}):
        fail({"lead": "abc" * 1024, "bad": bad}, TypeError)
    fail({None: None}, TypeError)
    fail([], TypeError)
    require(writer.clear() is None, "final clear")
    del writer
    require(all(reply == want for reply, want in held), "old bytes changed")
    return dict(replies=calls, rejected=errors, retained=len(held))


def load(path):
    path = Path(path).resolve(strict=True)
    loader = ExtensionFileLoader("_fastobjects", str(path))
    spec = spec_from_file_location(loader.name, path, loader=loader)
    mod = module_from_spec(spec)
    loader.exec_module(mod)
    require(Path(mod.__file__).resolve() == path, "unexpected extension")
    return mod.make


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -I -B -S check.py PATH_TO_EXTENSION")
    print("PASS", check(load(sys.argv[1])))
