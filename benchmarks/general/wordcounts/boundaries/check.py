"""Differential tests on synthetic immutable documents. No clock or history data."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random
import re
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fastdiff
from seams import word_gaps


def scalar(old, new, a, b, p, q):
    while a < b and p < q and old[a] == new[p]:
        a += 1
        p += 1
    while a < b and p < q and old[b - 1] == new[q - 1]:
        b -= 1
        q -= 1
    return a, b, p, q


def blocks(old, new, a, b, p, q):
    # Literal slice comparisons, independent of startswith, endswith and memoryviews.
    for exponent in reversed(range(5, min(b - a, q - p).bit_length())):
        step = 1 << exponent
        if step <= min(b - a, q - p) and old[a:a+step] == new[p:p+step]:
            a += step
            p += step
        if step <= min(b - a, q - p) and old[b-step:b] == new[q-step:q]:
            b -= step
            q -= step
    return a, b, p, q


def documents(engines):
    count = 0

    def test(old, new, *limits):
        nonlocal count
        count += 1
        window = limits or (0, len(old), 0, len(new))
        expected = scalar(old, new, *window), blocks(old, new, *window)
        for api in engines:
            for fn, answer in zip((api.bounds, api.peel), expected):
                got = fn(old, new, *limits)
                if type(got) is not tuple or any(type(x) is not int for x in got) or got != answer:
                    raise AssertionError((fn.__name__, window, len(old), len(new), got, answer))

    tiny = [bytes(seq) for k in range(6) for seq in product((0, 255), repeat=k)]
    for old, new in product(tiny, repeat=2):
        test(old, new)
    for c in range(256):
        test(b"A" * 65 + bytes([c]) + b"\0" * 64, b"A" * 65 + b"Z\0" + b"\0" * 64)

    # Independent common-prefix and suffix capacities, including overlapping
    # runs. A single "!" separates their copies in the longer document.
    for n in (31, 32, 33, 63, 64, 65, 80, 95, 96, 97, 127, 129, 191, 224, 255, 256, 289):
        values = sorted({n, n - 1, *(i for i in range(n+1) if i % 32 in (0, 1, 31))})
        x = b"a" * n
        for h, t in product(values, repeat=2):
            y = b"a" * h + b"!" * max(1, n - h - t) + b"a" * t
            test(x, y)
            test(y, x)
            test(x.decode(), y.decode())
    for n in (0, 1, 15, 16, 17, 31, 32, 33, 63, 64, 65, 255, 256, 257, 1023, 1024,
              1025, 4095, 4096, 4097, 16384, 65535, 65536, 65537):
        for inside, wider in (("A", "ÿ"), ("é", "Ā"), ("A", "𐐷"), ("Ω", "😀"),
                              ("☃", "\udfff"), ("😀", "😁"), ("𐀀", "𠀀")):
            shared = inside * n
            test(shared + wider + shared, shared + shared)
            test(shared + shared, shared + wider + shared)
            test(inside + shared, wider + shared)
            test(shared + inside, shared + wider)
            test(inside + shared + inside, wider + shared + wider, 1, n+1, 1, n+1)
    test("\ud800\udc00", "𐀀")
    test("e\u0301\0x", "é\0x")
    test("A\0😀\ud800x", "A\0😀\udc00x")
    chunk = bytes(range(256)) * 4096
    for new in (chunk, bytes(bytearray(chunk)), b"head" + chunk, chunk + b"tail",
                chunk[:524287] + b"!" + chunk[524288:], b"!" + chunk[1:-1] + b"!",
                chunk[:300000] + chunk[800000:]):
        test(chunk, new)
    test(chunk, chunk, 7, len(chunk) - 137, 263, len(chunk))

    rng = Random(360217)
    alphabet = "\0.Aaz9_ ÿĀ字\ud800\udfff\U0010ffff"
    for i in range(1500):
        n = rng.randrange(800)
        if i % 2:
            word = lambda n: "".join(rng.choices(alphabet, k=n))
        else:
            word = rng.randbytes
        old = word(n)
        a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        new = old[:a] + word(rng.randrange(160)) + old[b:]
        test(old, new)
        p, q = sorted((rng.randrange(len(new) + 1), rng.randrange(len(new) + 1)))
        test(old, new, a, b, p, q)
        test(old, old, a, b, 0, n)
    return count


def overlap(engines):
    """Exhaust each pair of block capacities for one through 32 available blocks."""
    count = 0
    for units in range(1, 33):
        m = 32 * units + units % 32
        old = b"x" * m
        for a, b in product(range(units + 1), repeat=2):
            h = min(m, 32 * a + (b % 32))
            t = min(m, 32 * b + (a % 32))
            new = b"x" * h + b"!" * max(1, m - h - t) + b"x" * t
            expected = blocks(old, new, 0, m, 0, len(new))
            for api in engines:
                assert api.peel(old, new) == expected
                assert api.peel(old.decode(), new.decode()) == expected
            count += 1
    return count


def invalid(engines):
    class Text(str):
        pass

    class Binary(bytes):
        pass

    class Number(int):
        pass

    class Pretend(type):
        def __eq__(self, other):
            return True

    class AnotherText(str, metaclass=Pretend):
        pass

    for api in engines:
        for fn in (api.bounds, api.peel):
            def reject(exc, *args):
                try:
                    fn(*args)
                except exc:
                    return
                raise AssertionError((fn.__name__, "did not reject", args))
            for value in (None, Text(""), AnotherText(""), Binary(), bytearray(), memoryview(b"")):
                reject(TypeError, value, value)
            reject(TypeError, "", b"")
            reject(TypeError, b"", "", 0, 0, 0, 0)
            reject(TypeError, "a", "a", 0, 1)
            for i in (True, Number(0), 1.0):
                reject(TypeError, b"a", b"b", i, 1, 0, 1)
            for w in ((-1, 1, 0, 1), (0, 0, 1, 0), (0, 2, 0, 1), (0, 1, 0, 2**300)):
                reject(ValueError, "a", "b", *w)


def integration(engines, checkout):
    sys.path.insert(0, str(checkout.resolve()))
    from speedups import words
    from benchmarks.general.wordcounts import incremental

    def counts(doc):
        return Counter(re.findall(rb"\b[A-Za-z_]\w*\b", doc))

    def verify(old, new, gaps):
        x = y = 0
        removed, added = [], []
        for a, b, p, q in gaps:
            assert x <= a <= b <= len(old) and y <= p <= q <= len(new)
            assert old[x:a] == new[y:p]
            for doc, pos in ((old, a), (old, b), (new, p), (new, q)):
                if pos and pos < len(doc):
                    assert re.match(rb"\W", doc[pos-1:pos])
            removed.append(old[a:b])
            added.append(new[p:q])
            x, y = b, q
        assert old[x:] == new[y:]
        assert counts(old) + counts(b" ".join(added)) == counts(new) + counts(b" ".join(removed))

    rng = Random(7741)
    source = b" ".join(rng.choices([b"a", b"bb", b"foo", b"foo4", b"9skip", b"_"], k=3300))
    docs = [b"", b"a" * 80, b"a" * 63 + b"!" + b"a" * 64, source,
            b"." + source[1:-1] + b"!", b"X" * 4097, b"X" * 2000 + b"\x80" + b"X" * 2097,
            source, source]
    for j in range(60):
        doc = docs[-1]
        for _ in range(j % 4 + 1):
            i = rng.randrange(len(doc) + 1)
            doc = doc[:i] + rng.randbytes(rng.randrange(38)) + doc[i + rng.randrange(35):]
        docs.append(doc)
    for old, new in zip(docs, docs[1:]):
        current = words._gaps(old, new)
        assert current == incremental._gaps(old, new)
        verify(old, new, current)
        for api in engines:
            assert word_gaps(old, new, api.peel, words) == current
            verify(old, new, word_gaps(old, new, api.bounds, words))
    return len(docs) - 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    g = parser.add_mutually_exclusive_group()
    g.add_argument("--native", type=Path)
    g.add_argument("--build", action="store_true")
    parser.add_argument("--checkout", type=Path, help="matching repository root for word-gap parity")
    args = parser.parse_args()
    if not __debug__:
        parser.error("run with assertions enabled")
    with tempfile.TemporaryDirectory() as d:
        engines = [fastdiff]
        if args.build:
            from build import build
            args.native = build(Path(d))
        if args.native:
            engines.append(fastdiff.load(args.native))
        invalid(engines)
        count = documents(engines)
        print(count, "pairs and windows per API on", len(engines), "implementation(s)")
        print(overlap(engines), "additional capacity pairs in both bytes and text")
        if args.checkout:
            print(integration(engines, args.checkout), "word edits passed")


if __name__ == "__main__":
    main()
