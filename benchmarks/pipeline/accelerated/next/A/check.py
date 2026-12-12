"""Focused checks for an explicitly supplied, trusted _fastrows extension."""

import argparse
import gc
import json
import sys
import weakref
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns
from unittest.mock import patch


def load(path):
    path = path.resolve(strict=True)
    spec = spec_from_file_location("_fastrows", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    assert Path(module.__file__).resolve() == path
    return module.make


def wire(names, values):
    rows = sorted(zip(names, values, strict=True))
    text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return (text + "\n").encode("ascii")


def expect(error, call, *args):
    try:
        call(*args)
    except error as exc:
        assert type(exc) is error
        return exc
    raise AssertionError(f"expected {error.__name__}")


def mixed_widths(make):
    names = ("\U00010000", "\ud800\udc00", "café\n", "\ue000", "one")
    writer = make(names)
    held = []
    for n in (0, 7, 8, 15, 16, 31, 32, 63, 64, 257):
        pad = "x" * n
        for mark in ('"', "\\", "\0", "\n", "\x1f", "\x7f", "é", "\udfff"):
            values = (pad + mark + "漢", "\U00010000" + pad + mark,
                      mark + pad + "\ud800", "\ud800\udc00", pad + mark + pad)
            actual = writer.encode(values)
            assert type(actual) is bytes and actual == wire(names, values)
        held.append((actual, values))
    writer.clear()
    assert all(old == wire(names, values) for old, values in held)


def interrupted(make):
    original = json.JSONEncoder.encode
    names = ("z", "c", "b", "a")
    before = (10, "café", "漢", "α")
    marker = MemoryError("stop during the third changed string")
    peer = make(("p",))
    early = "\x00".join(("early", "Ω" * 71))
    escaped = []
    seen = []
    holder = []

    def hook(encoder, text):
        seen.append(text)
        if text == "stop":
            expect(RuntimeError, holder[0].clear)
            expect(RuntimeError, holder[0].encode, before)
            expect(RuntimeError, holder[0].encode, (0, 1, 2, 3))
            assert peer.encode((8,)) == b'[["p",8]]\n'
            raise marker
        result = original(encoder, text)
        if text == early:
            escaped.append(result)
        return result

    with patch.object(json.JSONEncoder, "encode", hook):
        writer = make(names)
    holder.append(writer)
    assert seen == ["a", "b", "c", "z"]
    saved = writer.encode(before)
    seen.clear()
    refs = sys.getrefcount(early)
    try:
        raise LookupError("outer handler")
    except LookupError as outer:
        assert expect(MemoryError, writer.encode, (11, "stop", "\ud800", early)) is marker
        assert sys.exc_info()[1] is outer
    assert seen == [early, "\ud800", "stop"]
    marker.__traceback__ = marker.__context__ = None
    seen.clear()
    gc.collect()
    assert sys.getrefcount(early) == refs
    copies = [bytearray(escaped[0], "ascii").decode("ascii")]
    assert sys.getrefcount(escaped[0]) == sys.getrefcount(copies[0])
    # Force a new assembly with an edit outside the interrupted patches.
    retry = (999, *before[1:])
    assert writer.encode(retry) == wire(names, retry)
    assert saved == wire(names, before)
    holder.clear()


def dispatch(make):
    # A captured ordinary method still observes changes to its global helper.
    writer = make(("x",))
    with patch.object(json.encoder, "encode_basestring_ascii", side_effect=LookupError):
        expect(LookupError, writer.encode, ("é\n",))
    assert writer.encode(("é\n",)) == wire(("x",), ("é\n",))

    class Derived(str):
        pass

    standard = json.JSONEncoder().encode
    invalid = {"class": Derived('"text"'), "type": 3, "wide": "é", "lone": "\ud800"}

    class Static:
        @staticmethod
        def encode(text):
            return invalid[text] if text in invalid else standard(text)

    with patch.object(json, "JSONEncoder", Static):
        writer = make(("x",))
    for text, error in (("class", TypeError), ("type", TypeError),
                        ("wide", ValueError), ("lone", UnicodeEncodeError)):
        expect(error, writer.encode, (text,))
        assert writer.encode(("fine",)) == b'[["x","fine"]]\n'

    class Receiver:
        def __init__(self):
            refs.append(weakref.ref(self))

        def encode(self, text):
            return standard(text)

    refs = []
    with patch.object(json, "JSONEncoder", Receiver):
        writer = make(("x",))
    writer.clear()
    refs[0]().writer = writer
    del writer
    gc.collect()
    assert refs[0]() is None


def compare(previous, current):
    """Optional paired microcheck with synthetic strings only."""
    assert previous is not current
    rng = Random(958)
    names = tuple(f"field {i}" for i in reversed(range(48)))
    print("Warm median ns per frame and median paired ratio over nine rounds")
    for label, left, right, changes, loops in (
        ("controls", "\t\n", '"\\', 48, 500),
        ("Latin", "éà", "ùç", 48, 500),
        ("BMP", "漢字世間", "你好あい", 48, 500),
        ("surrogates", "🍋あ\ud800", "\udc00🌕界", 48, 500),
        ("one change", "🍋あ\ud800", "\udc00🌕界", 1, 2500),
        ("long", "\U00010001\ud800\0α\"\\" * 150, "\U00010002\udc00\x1fβ\"\\" * 150, 48, 12),
    ):
        a, b = (tuple(prefix + str(i) for i in range(48)) for prefix in (left, right))
        b = b[:changes] + a[changes:]
        expected_a, expected_b = wire(names, a), wire(names, b)
        methods = [factory(names).encode for factory in (previous, current)]
        for fn in methods:
            for _ in range(2):
                assert fn(a) == expected_a and fn(b) == expected_b
        old, new = [], []
        order = [0, 1]
        for _ in range(9):
            rng.shuffle(order)
            for index in order:
                fn = methods[index]
                start = perf_counter_ns()
                for _ in range(loops):
                    fn(a)
                    fn(b)
                elapsed = perf_counter_ns() - start
                (old, new)[index].append(elapsed / (2 * loops))
        ratio = median(x / y for x, y in zip(old, new))
        print(f"{label:12} {median(old):9.1f} -> {median(new):9.1f}   {ratio:.3f}x")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extension", type=Path)
    parser.add_argument("--compare", type=Path, help="trusted prior build for synthetic checks")
    args = parser.parse_args()
    candidate = load(args.extension)
    mixed_widths(candidate)
    interrupted(candidate)
    dispatch(candidate)
    print("OK - mixed Unicode, captured callbacks, recovery, dispatch and release")
    if args.compare:
        if args.compare.samefile(args.extension):
            parser.error("choose two different extension files")
        compare(load(args.compare), candidate)
