"""Literal, algebraic and binary-format checks for the SGR1 record grammar."""

import random
import struct
from itertools import groupby

if "." in __package__:
    from .. import histogram, phrases
    from ..matcher import Matcher
else:
    import histogram
    import phrases
    from matcher import Matcher
from .differential import cases, check, damaged, literal_hits, rejects, seal


def ordinary():
    archives = rows = slices = 0

    def pieces(r):
        yield b""
        for j in range(0, len(r), 3):
            yield r[j:j+3]
        yield b""

    def runs(r):
        yield b"ignored", 0
        for byte, seq in groupby(r):
            yield bytes((byte,)), sum(1 for _ in seq)
        yield b"", 37

    for label, records, patterns in cases():
        m = Matcher(patterns)
        counts = [len(literal_hits(r, patterns)) for r in records]
        encodings = [
            phrases.encode(records),
            phrases.encode(records, width=1),
            phrases.encode(records, width=7),
            phrases.encode_parts(pieces(r) for r in records),
            phrases.encode_runs(runs(r) for r in records),
            phrases.encode_shared(records),
        ]
        for j, blob in enumerate(encodings):
            check(type(blob) is bytes, label, j, "encoded type")
            a = phrases.Archive(blob)
            check(len(a) == len(records) and list(a) == records, label, j, "iteration")
            check(a.raw_bytes == sum(map(len, records)), label, j, "length sum")
            check(a.counts(m) == counts and a.count(m) == sum(counts), label, j, "matches")
            for i, r in enumerate(records):
                k = i - len(records)
                check(a.length(i) == a.length(k) == len(r), label, j, i, "length")
                check(a[i] == a[k] == r, label, j, i, "record")
                for u, v in ((None, 3), (1, -1), (-3, None), (7, 2), (-19, 11),
                             (len(r)//2 - 1, len(r)//2 + 3), (-10**30, 10**30)):
                    check(a.part(k, u, v) == r[u:v], label, j, i, "slice", u, v)
                    slices += 1
            for i in (-len(records) - 1, len(records)):
                rejects(IndexError, lambda: a[i], "index", i)
                rejects(IndexError, lambda: a.length(i), "length", i)
                rejects(IndexError, lambda: a.part(i, 0, 0), "empty slice", i)
            archives += 1
            rows += len(records)
    return archives, rows, slices


def wire(pairs, roots, payload):
    head = struct.pack("<4sIII", b"SGR1", len(roots), len(pairs), len(payload))
    nodes = b"".join(struct.pack("<II", *p) for p in pairs)
    return seal(head + nodes + struct.pack(f"<{len(roots)}I", *roots) + payload)


def structural():
    tag = 1 << 31
    p = [(tag, 2), (tag + 2, 3), (1, 2), (3, 3)]
    good = wire(p, [4, 0, 2, 4], b"abc")
    check(list(phrases.Archive(good)) == [b"abcabc", b"", b"c", b"abcabc"], "SGR1 fixture")
    duplicate = wire([(tag, 1), (tag + 1, 2), (1, 2)], [3], b"aa")
    check(list(phrases.Archive(duplicate)) == [b"aa"], "distinct equal literals")
    # A right-growing chain has height equal to its number of nodes.
    chain = [(tag, 1)] + [(i, 1) for i in range(1, 129)]
    check(phrases.Archive(wire(chain[:-1], [128], b"x"))[0] == b"x" * 128, "height 128")
    bad = [
        seal(b"OLD!" + good[4:-4]), seal(good[:-5]), seal(good[:-4] + b"\0"),
        wire(p, [5], b"abc"), wire(p, [3], b"abc"), wire(p, [4], b"abcd"),
        wire([(tag, 0)], [1], b""), wire([(tag + 1, 2)], [1], b"aa"),
        wire([(tag, 3)], [1], b"ab"), wire([(tag, 1), (tag, 2)], [2], b"ab"),
        wire(chain, [129], b"x"),
        wire([(tag, 1)] + [(i, i) for i in range(1, 64)], [64], b"x"),
    ]
    for pair in [(0, 1), (1, 0), (1, 2), (2, 1), (1, 3)]:
        bad.append(wire([(tag, 1), pair], [2], b"x"))
    for i, blob in enumerate(bad):
        rejects(ValueError, lambda: phrases.Archive(blob), "SGR1 structure", i)
    return len(bad) + damaged(phrases, "SGR1")


def limits():
    rejects(TypeError, lambda: phrases.encode(["x"]), "non-byte record")
    rejects(TypeError, lambda: phrases.encode_parts([["x"]]), "non-byte chunk")
    rejects(TypeError, lambda: phrases.encode_runs([[("x", 0)]]), "non-byte run")
    rejects(TypeError, lambda: phrases.encode_runs([[(b"x", 1.0)]]), "floating count")
    rejects(TypeError, lambda: phrases.encode_shared([b"x", "y"]), "non-byte template record")
    rejects(IndexError, lambda: phrases.encode_shared([b"x"], reference=-2), "bad template index")
    rejects(ValueError, lambda: phrases.encode_runs([[(b"x", -1)]]), "negative run")
    rejects(OverflowError, lambda: phrases.encode_runs([[(b"ab", 1 << 62)]]), "large run")
    rejects(OverflowError, lambda: phrases.encode_runs([[(b"x", (1 << 63) - 1), (b"y", 1)]]),
            "joined length overflow")
    for width in (-1, 0):
        rejects(ValueError, lambda: phrases.encode([b"abc"], width=width), "width", width)
        rejects(ValueError, lambda: phrases.encode_shared([b"abc"], minimum=width), "minimum", width)
    blob = phrases.encode([b"abc", b"", b"abcdef"])
    rejects(ValueError, lambda: phrases.Archive(blob, max_materialize=-1), "negative cap")
    a = phrases.Archive(blob, max_materialize=3)
    check(a[0] == a.part(2, 0, 3) == b"abc", "exact cap")
    rejects(ValueError, lambda: a[2], "record beyond cap")
    rejects(ValueError, lambda: list(a), "iteration beyond cap")
    rejects(ValueError, lambda: a.part(2, 1, 5), "slice beyond cap")
    a = phrases.Archive(blob, max_materialize=0)
    check(a[1] == a.part(2, 2, 1) == b"", "empty under zero cap")


def shifted():
    """Share interior intervals with unrelated prefixes, suffixes and orders."""
    rng = random.Random(306731)
    tested = 0
    for base in (bytes(range(256)), b"\0" * 257, b"aabbaba" * 37, rng.randbytes(283)):
        a, b, c, d = base[:59], base[59:118], base[118:183], base[183:]
        k = len(base) // 2
        edit = base[:k] + bytes((base[k] ^ 1,)) + base[k+1:]
        rows = [b"", c+a+d+b, b"head" + base + b"tail", base, edit, base[11:-9],
                d+b"/"+b+a+b"|"+c, b"$"+base[3:197], base[-92:]+base[:91],
                b"abc"+base+b"x"+base+b"y", b"\0", base]
        patterns = [base[57:63], base[k-4:k+6], b"aba", b"\0", b"\0\0", b"aba",
                    d[-3:]+b"/"+b[:3], base[-4:] + b"x" + base[:4]]
        m = Matcher(patterns)
        expected = [len(literal_hits(r, patterns)) for r in rows]
        for ref in (0, 1, 3, 3 - len(rows)):
            for width in (1, 7, 23, 24, 25, 64, 127, len(base), len(base) + 1):
                blob = phrases.encode_shared(iter(rows), reference=ref, minimum=width)
                archive = phrases.Archive(blob)
                check(list(archive) == rows and archive.raw_bytes == sum(map(len, rows)),
                      "shifted reconstruction", tested, ref, width)
                check(archive.counts(m) == expected and archive.count(m) == sum(expected),
                      "shifted counts", tested, ref, width)
                for i, row in enumerate(rows):
                    for lo in (0, 51, 111, k-4, 174, len(base)-6):
                        check(archive.part(i, lo, lo+17) == row[lo:lo+17],
                              "shifted part", tested, ref, width, i, lo)
                tested += 1
    # The affine offsets are deliberate. A single anchor in the unique-byte
    # template suffices to share it in both other records.
    data = bytes(range(256))
    rows = [b"103/" + data + b"/", data, b"~" + data + b"abc"]
    archive = phrases.Archive(phrases.encode_shared(rows, reference=-2))
    check(list(archive) == rows and archive.literal_bytes == 265, "whole shifted template")
    return tested + 1


class BoundedMatcher:
    """Guard against accidental expansion during symbolic count tests."""
    def __init__(self, patterns):
        self.matcher = Matcher(patterns)
        self.scanned = 0

    def step(self, state, data):
        self.scanned += len(data)
        check(self.scanned <= 65536, "unexpected literal work")
        return self.matcher.step(state, data)


def interval(row, lo, hi):
    """Read by modular indexing without constructing the repeated words."""
    start = 0
    output = bytearray()
    for word, copies in row:
        end = start + len(word) * copies
        for j in range(max(start, lo), min(end, hi)):
            output.append(word[(j - start) % len(word)])
        start = end
    return bytes(output)


def symbolic():
    n = 10**12 + 7
    repeat = (b"ab", n)
    c = (b"c", 1)
    rows = [[repeat], [c, repeat, c], [repeat, c, repeat],
            [(b"b", 1), repeat, (b"a", 1)], [], [repeat]]
    blob = phrases.encode_runs(rows)
    a = phrases.Archive(blob, max_materialize=64)
    lengths = [2*n, 2*n+2, 4*n+1, 2*n+2, 0, 2*n]
    check([a.length(i) for i in range(len(a))] == lengths, "symbolic lengths")
    check(a.raw_bytes == sum(lengths), "symbolic expanded size")
    for i, row in enumerate(rows):
        size = lengths[i]
        for mid in (0, 1, n, 2*n, size - 1, size):
            lo, hi = max(0, mid - 32), min(size, mid + 32)
            check(a.part(i, lo, hi) == interval(row, lo, hi), "symbolic interval", i, lo, hi)
        check(a.part(i, -64) == interval(row, max(0, size-64), size), "symbolic suffix", i)
    rejects(ValueError, lambda: a.part(-1, 0, 65), "symbolic slice cap")
    patterns = [b"ab", b"ba", b"aba", b"bab", b"ab", b"aa", b"cab", b"abc", b"abab", b"bca"]
    expected = [6*n-4, 6*n-2, 12*n-5, 6*n, 0, 6*n-4]
    m = BoundedMatcher(patterns)
    check(a.counts(m) == expected, "symbolic per-row matches")
    check(a.count(m) == sum(expected), "symbolic matches")
    by_id = [6*n, 6*n-4, 6*n-5, 6*n-5, 6*n, 0, 2, 2, 6*n-6, 1]
    frequencies = histogram.profile(a, m.matcher, max_entries=4096)
    check(frequencies["counts"] == by_id and sum(by_id) == sum(expected), "symbolic histogram")
    cap = frequencies["entries"]
    check(histogram.counts(a, m.matcher, max_entries=cap) == by_id, "exact symbolic cache")
    rejects(MemoryError, lambda: histogram.counts(a, m.matcher, max_entries=cap-1),
            "small symbolic cache")
    before = m.scanned
    report = a.profile(m)
    check(report["matches"] == sum(expected) and report["bytes_scanned"] == m.scanned - before,
          "symbolic profile", report)
    check(report["cache_hits"] > 0 and report["entries"] > 0, "missing reuse")
    for operation in (a.count, a.counts, a.profile):
        limit = report["entries"]
        rejects(MemoryError, lambda: operation(m, max_entries=limit-1), "entry cap")
        check(operation(m, max_entries=limit) == operation(m), "exact entry cap")

    # Maximal node length, aggregate byte and occurrence sums wider than 64 bits.
    length = (1 << 63) - 1
    biggest = phrases.encode_runs([[(b"x", length)]] * 3)
    b = phrases.Archive(biggest, max_materialize=4)
    check(b.raw_bytes == 3 * length and b.part(-1, -4) == b"xxxx", "length boundary")
    mono = BoundedMatcher([b"x", b"xx", b"xxx", b"xxx"])
    check(b.counts(mono) == [4 * length - 5] * 3, "wide per-row counts")
    check(b.count(mono) == 3 * (4 * length - 5), "wide aggregate")
    check(histogram.counts(b, mono.matcher, max_entries=4096) ==
          [3*length, 3*(length-1), 3*(length-2), 3*(length-2)], "wide per-pattern counts")
    return len(blob), a.raw_bytes, report, frequencies


def run() -> None:
    limits()
    archives, rows, slices = ordinary()
    shared = shifted()
    corrupt = structural()
    size, expanded, report, frequencies = symbolic()
    print("SLP", archives, "archives", rows, "rows", slices, "slices", corrupt, "rejections")
    print("shifted", shared, "template checks")
    print("symbolic", size, "bytes", expanded, "expanded", report)
    print("symbolic per-pattern", frequencies)


if __name__ == "__main__":
    run()
