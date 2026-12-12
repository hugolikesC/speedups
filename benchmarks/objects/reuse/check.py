"""Check a specific, trusted _fastobjects binary for this GIL CPython."""
from __future__ import annotations

import gc
import importlib.util
import json
from pathlib import Path
import sys


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def exercise(make):
    held = []
    count = rejected = 0
    writer = make()
    base = writer.__sizeof__()

    def capacity():
        n = writer.__sizeof__() - base
        require(0 <= n <= 65536, ("retained storage", n))
        return n

    def send(row, keep=False):
        nonlocal count
        want = json.dumps(row, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode("utf-8")
        before = tuple(row.items())
        got = writer.encode(row)
        require(type(got) is bytes and got == want, ("wrong bytes", count))
        require(len(row) == len(before) and all(k is key and v is value
                for (k, v), (key, value) in zip(row.items(), before)), "mutated record")
        if keep or count % 41 == 0:
            held.append((got, want))
        count += 1
        capacity()

    # An exceptionally long clean string needs no proportional scratch.
    send({"data": "z" * 1_000_003})
    require(not capacity(), "raw run copied into scratch")
    for fields in (63, 64, 65, 66, 130):
        writer.clear()
        row = {str(i): "a" * 2051 for i in range(fields)}
        send(row)
        if fields <= 64:
            require(not capacity(), "early spill")
        if fields == 65:
            require(capacity(), "missing bounded-run fallback")
        send(dict(reversed(row.items())))
        row.clear()
        send(row)

    # A deferred run can finish inside a UTF-8 character. Split at each
    # interior byte, vary trailing escapes, use the text in both positions.
    for ch in ("é", "漢", "\U00010000", "\U0010ffff"):
        for n in (256, 264, 2048, 4096, 65536):
            for k in range(1, len(ch.encode())):
                prefix = "q" * (n-k) + ch
                for suffix in ("", '"', "\\", "\0", "\n", "Ω" * 17):
                    text = prefix + suffix
                    send({text: -2**63, "": text, "ok": True, "next": 2**63-1})

    # Relocate the backing buffer between earlier and later insertion points.
    for size in (0, 1, 7, 8, 15, 16, 31, 247, 248, 255, 256, 257,
                 336, 340, 342, 683, 1366, 4097, 8193, 10921, 10923, 16401):
        clean = "~" * 509
        row = {clean: "b" * 257, "raw": "\0" * size, "tail": "π" * 515,
               "escaped": "k" * 263 + '"' + "漢" * size, "n": None}
        send(row, keep=True)
        row["raw"] = -size
        row[clean] = False
        send(row)
        del row["tail"]
        row["tail"] = clean
        send(row)

    def prime():
        writer.clear()
        send({"dense": "\x01" * 900})
        used = capacity()
        require(used > 2048, "expected a retained allocation")
        send({"small": True})
        require(capacity() == used, "scratch lost after a small reply")

    prime()
    send({"oversized": "\3" * 12000})
    require(not capacity(), "oversized allocation retained")
    prime()
    require(writer.clear() is None and not capacity(), "clear")
    writer.clear()

    class InvalidInt(int):
        def __index__(self):
            raise AssertionError("subclass conversion")

    class InvalidDict(dict):
        pass

    invalid = [(InvalidDict(), TypeError), ({3: 1}, TypeError), ({"x": 1.0}, TypeError)]
    for bad in (InvalidInt(3), [], b"bytes", 2**63, -2**63-1, 1 << 16384,
                "\udfff", "a"*8192 + "\ud800"):
        kind = ValueError if type(bad) in (int, str) else TypeError
        invalid.append(({"p": "w" * 8192, "b": "\n" * 7000, "x": bad}, kind))
    invalid.append(({"p": "w" * 8192, "d" * 262 + "\ud800": None}, ValueError))
    for row, kind in invalid:
        prime()
        try:
            writer.encode(row)
        except kind:
            rejected += 1
        else:
            raise AssertionError(("accepted invalid record", rejected))
        require(not capacity(), "failed call retained storage")
        send({"live": "retry" * 99, "x": 1})

    # Do not rely on clear() to release a successful call's Python objects.
    key = "left" * 1001
    value = "right" * 1099
    row = {key: value, "expand": "\r" * 2200}
    objects = (key, value, row)
    before = tuple(map(sys.getrefcount, objects))
    out = writer.encode(row)
    require(tuple(map(sys.getrefcount, objects)) == before, "retained input")
    clone = bytes(bytearray(out))
    require(sys.getrefcount(out) == sys.getrefcount(clone), "retained output")
    row.clear()
    del writer
    gc.collect()
    require(out == clone and all(a == b for a, b in held), "old reply changed")
    return count, rejected, len(held)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -I -B -S check.py PATH_TO_TRUSTED_EXTENSION")
    path = Path(sys.argv[1]).resolve(strict=True)
    spec = importlib.util.spec_from_file_location("_fastobjects", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    require(Path(mod.__file__).resolve() == path, "unexpected binary")
    n, invalid, cold = exercise(mod.make)
    print(f"{n} exact replies, {invalid} rejections, {cold} retained replies checked.")
