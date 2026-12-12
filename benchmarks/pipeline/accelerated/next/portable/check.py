"""Independent fixed-row checks using the public compiler and loader."""
from __future__ import annotations

import argparse
import gc
from itertools import islice
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

LIMIT = 10**18


def reference(names, values):
    pairs = sorted(zip(names, values, strict=True), key=lambda row: row[0])
    text = json.dumps(pairs, allow_nan=False, ensure_ascii=True, separators=(",", ":"))
    return (text + "\n").encode("ascii")


def blocks(source, size=83):
    items = iter(source)
    while block := tuple(islice(items, size)):
        yield block


def ascii_vectors():
    yield ""
    fill = "~z a/09!" * 5
    for n in range(1, 34):
        for i in range(n):
            for c in range(128):
                yield fill[:i] + chr(c) + fill[i+1:n]
    for n, start in ((8, 3), (16, 7), (17, 8)):
        for a in range(128):
            for b in range(128):
                yield fill[:start] + chr(a) + chr(b) + fill[start+2:n]


def numeric_vectors():
    # Exercise every two-digit group at every even decimal offset. Add a
    # leading digit for interior groups so that 00 really needs two bytes.
    for offset in range(0, 18, 2):
        base = 10**17 if offset < 16 else 0
        for pair in range(100):
            value = base + pair * 10**offset
            yield value
            yield -value


def exercise(make):
    held = []
    replies = rejected = ascii_count = 0

    def send(writer, names, values):
        nonlocal replies
        expected = reference(names, values)
        result = writer.encode(values)
        if type(result) is not bytes or result != expected:
            raise AssertionError(("reply", replies, expected[:100], repr(result)[:100]))
        if replies % 29 == 0 or len(expected) > 65536:
            held.append((result, expected))
        replies += 1

    def reject(error, fn, arg):
        nonlocal rejected
        try:
            fn(arg)
        except error:
            rejected += 1
            return
        raise AssertionError(("missing", error.__name__, replies))

    def sequence(names, *rows):
        writer = make(names)
        for row in rows:
            send(writer, names, row)
        writer.clear()

    sequence((), (), ())
    for group in blocks(ascii_vectors()):
        ascii_count += len(group)
        names = tuple(f"v-{i:02}" for i in reversed(range(len(group))))
        sequence(names, group, group[::-1])
        # Independently exercise the layout with the same strings as names.
        labels = tuple(dict.fromkeys(reversed(group)))
        sequence(labels, tuple(range(len(labels))))

    for group in blocks(numeric_vectors()):
        names = tuple(f"k{i}" for i in range(len(group)))
        sequence(names, group, tuple(-v for v in group), group[::-1])

    # Keep the total width constant across every switch. Signed transitions
    # at zero have an extra sign-byte difference. Untouched runs shift.
    labels = ("a", "b", "c", "d", "e", "f", "g", "h")
    anchor = "abc\x00\u03a9" + " " * 257
    for k in range(19):
        p = 10**k
        row = (p-1, anchor, -p, None, p, anchor, -(p-1), "")
        swapped = (p, anchor, -(p-1), None, p-1, anchor, -p, "")
        sequence(labels, row, swapped, row, tuple(reversed(row)))
        if p < LIMIT:
            sequence(labels, swapped, (p+1, anchor, -p-1, None, p, anchor, -p, ""))

    # Old escaped strings and raw text can share a byte width with integers.
    # Pad the first sorted label to shift every payload through all residues.
    texts = (None, "\t", "\\", '"', "\x7f", "é", "\ud800", "\ud800\udc00",
             "\U00010000") + tuple("x" * k for k in range(19))
    widths = [len(json.dumps(s, ensure_ascii=True)) for s in texts]
    numeric = tuple(10**(n-1) if n <= 19 else -LIMIT for n in widths)
    for pad in range(8):
        names = tuple(f"z{i}" for i in range(1, len(texts))) + ("!" * pad,)
        sequence(names, texts, numeric, texts, tuple(int(str(n)) for n in numeric))

    # Sorted Unicode labels that can serialize identically must remain
    # distinct. Move escaped insertions between the ends of unchanged runs.
    names = ("\U00010000", "\x00", "", "z", "\ud800\udc00", "é", "\udfff", "\uffff")
    special = ("\x1f", "\x7f", "\\", '"', "\x80", "\u2028", "\udc00", "\U0010ffff")
    writer = make(names)
    for size in (8, 16, 32, 64, 128, 256, 1024, 4096, 65536):
        for shift in (-1, 0, 1):
            n = size + shift
            clean = "~" * n
            base = (clean, 0, clean, -1, None, clean, "keep", 10)
            send(writer, names, base)
            for mark in special:
                row = (clean[:7] + mark + clean[7:], 0, clean, -1, None,
                       clean[:-7] + mark + clean[-7:], "keep", 10)
                send(writer, names, row)
            send(writer, names, base)

    class FakeInt(int):
        def __eq__(self, other):
            raise AssertionError("subclass comparison")

    class FakeText(str):
        def __hash__(self):
            raise AssertionError("subclass hash")

    class FakeTuple(tuple):
        pass

    reject(TypeError, make, FakeTuple(names))
    reject(TypeError, make, (FakeText("a"),))
    reject(ValueError, make, ("é", "\u00e9"))
    reject(TypeError, writer.encode, FakeTuple(base))
    reject(ValueError, writer.encode, base[:-1])
    invalid = (True, False, FakeInt(1), FakeText("ok"), 1.0, b"x", [],
               -LIMIT-1, LIMIT+1, -(2**63), 2**63, 2**65536, -(2**65536))
    old = (1, 0, 1111, "ok", 5555, 1, 0, "")
    row = (999, '"', 7777, "a" * 25, None, "\x7f", "X", -LIMIT)
    for bad in invalid:
        writer.clear()
        writer.clear()
        send(writer, names, old)
        for j in sorted(range(len(names)), key=names.__getitem__):
            # Vary the number and kind of staged patches before the fault.
            attempt = row[:j] + (bad,) + row[j+1:]
            reject(ValueError if type(bad) is int else TypeError, writer.encode, attempt)
            send(writer, names, tuple(list(old)))
            send(writer, names, row)
            send(writer, names, old)
    del writer
    gc.collect()
    if any(reply != expected for reply, expected in held):
        raise AssertionError("an old reply changed")
    return ascii_count, replies, rejected, len(held)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, help="trusted repository root")
    parser.add_argument("--module", type=Path, help="trusted prebuilt extension for this Python")
    args = parser.parse_args()
    root = (args.checkout or Path(__file__).resolve().parents[5]).resolve()
    sys.path.insert(0, str(root))
    from speedups import fastrows
    if Path(fastrows.__file__).resolve().parent != root / "speedups":
        raise RuntimeError("wrong package source")
    with TemporaryDirectory() as folder:
        path = args.module or fastrows.build(folder)
        make = fastrows.load(path)
        n, replies, rejected, retained = exercise(make)
        print(f"{n:,} ASCII probes, {replies:,} replies, {rejected:,} expected "
              f"rejections, {retained:,} held replies checked.")


if __name__ == "__main__":
    main()
