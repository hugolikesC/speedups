"""Check the integration of deferred copies and variable-width UTF-8 packets."""

from importlib.machinery import ExtensionFileLoader
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys


def require(test, detail):
    if not test:
        raise AssertionError(detail)


def load(path):
    path = Path(path).resolve(strict=True)
    loader = ExtensionFileLoader("_fastobjects", str(path))
    spec = spec_from_file_location(loader.name, path, loader=loader)
    module = module_from_spec(spec)
    loader.exec_module(module)
    require(Path(module.__file__).resolve() == path, "unexpected extension")
    return module.make


def exercise(make):
    writer = make()
    base = writer.__sizeof__()
    held = []
    replies = rejected = 0

    def capacity():
        n = writer.__sizeof__() - base
        require(0 <= n <= 65536, ("unexpected retained bytes", n))
        return n

    def match(row, keep=False):
        nonlocal replies
        before = tuple(row.items())
        actual = writer.encode(row)
        require(len(before) == len(row) and all(a is k and b is v for (a, b), (k, v)
                                               in zip(before, row.items())), "mutated input")
        expected = json.dumps(row, ensure_ascii=False, allow_nan=False,
                              separators=(",", ":")).encode("utf-8")
        require(type(actual) is bytes and actual == expected, ("wrong bytes", replies))
        if keep:
            held.append((actual, expected))
        replies += 1
        capacity()

    def clear():
        require(writer.clear() is None and capacity() == 0, "clear retained capacity")

    # Both key and value use the long path. Adding a 33rd pair exhausts
    # all 64 run slots and sends its 4 KiB value through ordinary scratch.
    row = {}
    for i in range(33):
        key = f"{i:03d}" + "界" * 84 + "x"
        require(len(key.encode()) == 256, "bad fixture")
        row[key] = "😀" * 1024
        if i >= 30:
            clear()
            match(row, True)
            require(bool(capacity()) == (i == 32), ("run limit", i))
    match(dict(reversed(row.items())))
    row.clear()
    match(row)
    clear()

    # A deferred prefix can end partway through a UTF-8 character.
    # Follow the continuation bytes with escapes and a long plain run.
    for n in (*range(223, 290), 511, 512, 513, 4096):
        for ch in ("é", "漢", "\U00010000", "\U0010ffff"):
            size = len(ch.encode())
            for cut in range(1, size):
                head = "q" * (n - cut) + ch
                for end in ('"', "\\", "\0", "\t", "\x1f" * 7):
                    text = head + end + "z" * 263
                    match({"\0": text, text: text, "x\\": -(1 << 63), "": True})
    clear()

    # Mix escapes with ordinary compact writes on each side of a run,
    # alternating a retained allocation and relocation to a larger buffer.
    common = "♥" * 171
    for n in (0, 1, 3, 7, 8, 9, 15, 16, 17, 31, 32, 33, 255, 256, 257, 339,
              340, 341, 342, 681, 682, 683, 1365, 1366, 2730, 5461, 10923):
        for offset in range(8):
            dense = "λ" * offset + "\x03" * n
            row = {"\n": common, common: dense, "A\0": common, "ü" * 8: False,
                   "é" * 9: "🧭" * 16, "tail": common + "\x0b" + dense, "": None}
            match(row, offset == 0)
            row[common] = row.pop(common)
            match(row)
            if n >= 10923:
                require(capacity() == 0, "retained oversized scratch")
        clear()

    # A failure after scratch growth must release it and discard the
    # call-local insertion points. Reusing this dictionary must succeed.
    for key, value, error in (("tail", [], TypeError), ("x" * 8 + "\udfff", True, ValueError),
                              ("tail", 1 << 63, ValueError), ("tail", common + "\ud800", ValueError),
                              ("tail", b"x", TypeError)):
        row = {common: "\x07" * 800, "large": common, "tail": 1}
        match(row)
        require(capacity() > 2048, "expected a heap allocation")
        row[key] = value
        try:
            writer.encode(row)
        except error:
            rejected += 1
        else:
            raise AssertionError("accepted bad record")
        require(capacity() == 0, "retained state after failure")
        row.clear()
        row[common] = "x" * 3
        match(row, True)

    # No scratch or insertion point should keep a payload alive.
    value = "🧭" * 2051 + "\0" * 900
    row = {common: value, "same": value}
    owners = (row, common, value)
    before = tuple(map(sys.getrefcount, owners))
    match(row, True)
    require(tuple(map(sys.getrefcount, owners)) == before, "retained a payload")
    require(capacity() > 2048, "expected retained capacity")
    clear()
    del writer
    require(all(got == expected for got, expected in held), "retained reply changed")
    return dict(replies=replies, rejected=rejected, retained=len(held))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -I -B -S check.py PATH_TO_EXTENSION")
    print("PASS", exercise(load(sys.argv[1])))
