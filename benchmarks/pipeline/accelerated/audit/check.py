"""Offline differential and lifetime checks for the strict fixed-row writer."""
from __future__ import annotations

import argparse
import gc
from importlib.machinery import EXTENSION_SUFFIXES
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

LIMIT = 10**18
PAIR = "\ud800\udc00"
POINT = "\U00010000"


class Rows(tuple):
    pass


class Name(str):
    pass


class Number(int):
    pass


def reference(names, values):
    text = json.dumps(sorted(zip(names, values, strict=True)), ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False)
    return (text + "\n").encode("ascii")


def require(ok, why):
    if not ok:
        raise AssertionError(why)


class _Checks:
    def __init__(self, make):
        self.make = make
        self.replies = self.rejections = 0

    def valid(self, writer, names, values):
        expected = reference(names, values)
        answer = writer.encode(values)
        self.replies += 1
        require(type(answer) is bytes, ("reply type", self.replies))
        if answer != expected:
            at = next((i for i, (a, b) in enumerate(zip(answer, expected)) if a != b),
                      min(len(answer), len(expected)))
            raise AssertionError(("reply", self.replies, "byte", at,
                                  answer[at:at + 30], expected[at:at + 30]))
        return answer

    def reject(self, error, method, arg):
        try:
            method(arg)
        except error:
            self.rejections += 1
            return
        raise AssertionError(("missing exception", error.__name__, self.rejections + 1))

    def layouts(self):
        for names in ((), ("",), ("b", "a"), ("z", "A", "a", "", "\x00", "\t", "\"", "\\"),
                      ("é", "e\u0301", POINT, PAIR, "\ud800", "\udfff", "\ue000", "\U0010ffff"),
                      tuple(f"{i:04d}\0{chr(i)}" for i in reversed(range(1025)))):
            writer = self.make(names)
            values = tuple(range(len(names)))
            old = self.valid(writer, names, values)
            self.valid(writer, names, values[::-1])
            writer.clear()
            writer.clear()
            self.valid(writer, names, (None,) * len(names))
            require(old == reference(names, values), "old layout answer changed")
            self.reject(ValueError, writer.encode, values + (0,))
            self.reject(TypeError, writer.encode, Rows(values))
        for bad in (None, "ab", ["a"], Rows(("a",)), (Name("a"),), (None,), (1,), (b"x",)):
            self.reject(TypeError, self.make, bad)
        for key in ("", "\0", "café", "\udfff", "s" * 4097):
            other = key.encode("utf-8", "surrogatepass").decode("utf-8", "surrogatepass")
            self.reject(ValueError, self.make, (key, "mid", other))

    def unicode(self):
        names = ("z", "a\n", POINT, PAIR)
        writer = self.make(names)
        # Complete code point range, including unpaired surrogates.
        for i in range(0, 0x110000, 4096):
            block = "".join(map(chr, range(i, i + 4096)))
            self.valid(writer, names, (block, None, i, -i))
        for end in (128, 256, 2048):
            block = "".join(map(chr, range(end)))
            self.valid(writer, names, (block, block[::-1], "\udfff\ud800", "\ud800\ud800"))
        for n in (0, 1, 2, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65,
                  127, 128, 129, 255, 256, 257, 1023, 1024, 1025, 4095, 4096,
                  4097, 16383, 16384, 16385, 65535, 65536, 65537):
            run = "a" * n
            for mark in ("\x00", "\x7f", "\n", '"', "\\", "é", "\u2028", "\udfff", "\U0010ffff"):
                self.valid(writer, names, (run + mark, mark + run, n, mark))
            self.valid(writer, names, ("\t" * n, "\x1f" * n, "\uabcd" * n, POINT * n))
        labels = ("a" * 65536 + "\n", "\0" * 8193, "\U0010ffff" * 8193)
        self.valid(self.make(labels), labels, (1, 2, 3))

    def rejected_and_recovered(self):
        names = ("z", "middle", "a", "b")
        writer = self.make(names)
        a, b = (-1, -2, 0, 1), (-2, -1, 0, 1)
        # On CPython these distinct tuples collide because hash(-1) == hash(-2).
        saved = self.valid(writer, names, a)
        for values in (b, a, (-LIMIT, LIMIT, None, 0), (PAIR, POINT, "\0", None),
                       (POINT, PAIR, "\0", None), a):
            self.valid(writer, names, values)
        for bad in (None, list(a), Rows(a), (-1, -2, False, 1), (-1, -2, 0, True),
                    (-1, -2, 0, 1.0), (-1, -2, 0, Number(1))):
            self.reject(TypeError, writer.encode, bad)
        self.valid(writer, names, ("same", -2, 0, 1))
        self.reject(TypeError, writer.encode, (Name("same"), -2, 0, 1))
        for bad in ((), a[:3], a + (1,)):
            self.reject(ValueError, writer.encode, bad)
        wrong = [(TypeError, v) for v in (True, 0.0, b"", (), [], {}, Name("x"), Number(1))]
        for n in (LIMIT + 1, 2**63, 2**64 + 1, 2**128 + LIMIT, 2**65536 + 1):
            wrong.extend(((ValueError, n), (ValueError, -n)))
        for i, (error, value) in enumerate(wrong):
            if i % 3 == 0:
                writer.clear()
            self.valid(writer, names, a)
            self.reject(error, writer.encode, ("changed", None, i, value))
            self.reject(error, writer.encode, (value, 8, 9, 10))
            # A changed reply forces a join of any mistakenly overwritten fragments.
            self.valid(writer, names, (-1, -2, 0, i + 2))
            self.valid(writer, names, a)
        writer.clear()
        self.reject(ValueError, writer.encode, (1, 2, 3, LIMIT + 9))
        self.valid(writer, names, b)
        require(saved == reference(names, a), "old answer changed after rejection")

    def partial_writes(self):
        names = tuple(map(str, reversed(range(257))))
        base = tuple(range(257))
        writer = self.make(names)
        self.valid(writer, names, base)
        for i in (0, 1, 7, 8, 31, 32, 63, 64, 127, 128, 255, 256):
            dirty = ["dirty"] * len(base)
            dirty[i] = True
            self.reject(TypeError, writer.encode, tuple(dirty))
            self.valid(writer, names, base)
            changed = list(base)
            changed[(i + 1) % len(base)] = None
            self.valid(writer, names, tuple(changed))
            self.valid(writer, names, base)

    def sources(self):
        def copied(text):
            return bytearray(text, "utf-8").decode("utf-8")

        names = ("queue\t0", "new📦", "city", "text\0")
        source = [copied(name) for name in names]
        writer = self.make(tuple(source))
        old = []
        for i in range(40):
            values = (str(i) * 33, "東京" * 19, "café", "x\0" + str(i % 5))
            source[:] = [copied(v) for v in values]
            result = writer.encode(tuple(source))
            source.clear()
            self.replies += 1
            require(type(result) is bytes, "mutable reply")
            old.append((result, reference(names, values)))
            if i % 8 == 0:
                gc.collect()
            if i % 11 == 0:
                writer.clear()
        writer.clear()
        del writer
        require(all(x == y for x, y in old), "reply changed after source replacement")

    def release(self):
        if (sys.implementation.name != "cpython" or not hasattr(sys, "getrefcount")
                or not getattr(sys, "_is_gil_enabled", lambda: True)()):
            return False

        def refs(items):
            return tuple(sys.getrefcount(item) for item in items)

        names = tuple(("label-" + str(i)) * 300 for i in range(2))
        layout = (names, *names)
        original = refs(layout)
        writer = self.make(names)
        rows = [(str(i) + "x" * 8192, LIMIT - i) for i in range(48)]
        bad = [(str(i) + "y" * 8192, LIMIT + 1 + i) for i in range(48)]
        items = rows + bad + [v for pair in rows + bad for v in pair]
        gc.collect()
        before = refs(items)
        replies = []
        for i in range(len(rows)):
            replies.append(self.valid(writer, names, rows[i]))
            self.reject(ValueError, writer.encode, bad[i])
        writer.clear()
        writer.clear()
        gc.collect()
        require(before == refs(items), "retained input reference after clear")
        copies = [bytes(bytearray(r)) for r in replies]
        require(refs(replies) == refs(copies), "retained reply reference after clear")
        self.valid(writer, names, rows[0])
        del writer
        gc.collect()
        require(before == refs(items), "retained input reference after destruction")
        require(original == refs(layout), "retained label reference after destruction")
        return True


def exercise(make):
    """Check one factory and return a small summary. No trusted fast path is used."""
    suite = _Checks(make)
    suite.layouts()
    suite.unicode()
    suite.rejected_and_recovered()
    suite.partial_writes()
    suite.sources()
    release = suite.release()
    return dict(replies=suite.replies, rejected=suite.rejections, refcounts=release,
                tuple_collision=hash((-1, -2)) == hash((-2, -1)))


def load(path):
    path = path.resolve(strict=True)
    if not path.name.endswith((".py", *EXTENSION_SUFFIXES)):
        raise ValueError("expected a trusted Python source or compatible extension module")
    name = path.name.split(".", 1)[0]
    if not name.isidentifier() or name in sys.modules:
        raise ValueError("run each module in a fresh process with a distinct import name")
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError("no module loader available")
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module.make


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--module-file", type=Path, help="explicit trusted module exporting make")
    mode.add_argument("--reference", action="store_true", help="exercise the local FixedRows package")
    args = parser.parse_args()
    if args.reference:
        sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
        from speedups import FixedRows
        factory = FixedRows
    else:
        factory = load(args.module_file)
    print(json.dumps(exercise(factory), sort_keys=True))
