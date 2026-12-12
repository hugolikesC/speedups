"""Run with python3 -B -m tests.differential from the grammar directory."""

import binascii
import random
import struct
import zlib
from dataclasses import dataclass

if "." in __package__:
    from .. import frontcode, histogram, phrases, prefix
    from ..matcher import Matcher
else:
    import frontcode
    import histogram
    import phrases
    import prefix
    from matcher import Matcher


def check(condition, *details):
    if not condition:
        raise AssertionError(details)


def rejects(exc, operation, *details):
    try:
        operation()
    except exc:
        return
    raise AssertionError(("accepted invalid input",) + details)


@dataclass
class Totals:
    panels: int = 0
    records: int = 0
    size: int = 0
    occurrences: int = 0
    cuts: int = 0
    queries: int = 0
    corrupt: int = 0
    streams: int = 0
    repetitions: int = 0
    histograms: int = 0


def cases():
    yield "empty", [], []
    yield "no patterns", [b"", b"abc", b"abc"], []
    yield "empty records", [b""] * 129, [b"a", b"\0"]
    yield "record boundaries", [b"abc", b"", b"def", b"gh", b"ij"], [b"cde", b"fgh", b"hij"]
    yield "overlap", [b"aba", b"a", b"", b"aba", b"abababa", b"aaaaa", b"ba"], [
        b"aba", b"a", b"aa", b"aaa", b"ba", b"b", b"aba", b"ab", b"a"]
    yield "suffix fallback", [b"ushers", b"hers", b"she", b"he", b"his", b"ushershe"], [
        b"hers", b"he", b"his", b"she", b"he", b"hershe", b"rs", b"s"]
    yield "binary", [bytes(range(256)), bytes(reversed(range(256))), b"\0", b"\xff\0",
                     b"\x80\x00\xff", b"\xff\0", b"\0\0\0", b""], [
        b"\0", b"\xff", b"\0\0", b"\xff\0", b"\x80", b"\x7f\x80", b"\x80\x7f"]
    words = ["", "café", "cafe\u0301", "cafe", "café", "東京", "東京駅", "東京\n",
             "📍", "📍\t", "📍\r\n", "A\0B", "A  B", "a  b", "a\u00a0b"]
    yield "text", [("labels/" + w).encode() for w in words], [
        s.encode() for s in ("café", "cafe", "\u0301", "é", "東京", "📍", "\0", "\n", "\r\n")
    ] + [b"\xc3", b"\xa9", b"\xe6\x9d", b"\xf0\x9f"]
    yield "common lengths", [b"k" * i + b"/" for i in (128, 0, 127, 16384, 16383, 129)], [
        b"k/", b"/", b"kk/", b"/k"]
    yield "wide", [bytes((i,)) for i in reversed(range(256))], [b"\xff", b"\0", b"xy"]
    for n in (127, 128, 129, 257):
        rows = [b"root/" + bytes((i % 73,)) + b"/" + bytes((i % 11,)) for i in range(n)]
        rows[::17] = [rows[0]] * len(rows[::17])
        yield f"block {n}", rows[::-1], [b"root", b"/", b"/\0", b"ot/", b"oot", b"/\x08"]
    for i, prefix in enumerate((bytes(range(32)), b"long-path/" * 7, b"\x00\xff" * 16)):
        suffixes = [bytes((n,)) for n in range(129)] if i < 2 else [b""] * 129
        yield f"shared {i}", [prefix + s for s in suffixes], [
            prefix[-4:], prefix[-2:] + b"\x01", prefix + b"\x00", b"path", b"\xff\0"]
    rng = random.Random(741905)
    alphabet = b"abbc//\x00\x80\xff"

    def word(n):
        return bytes(rng.choice(alphabet) for _ in range(n))

    for i in range(24):
        roots = [word(rng.randrange(12)) for _ in range(5)]
        rows = [rng.choice(roots) + word(rng.randrange(14)) for _ in range(13)]
        rows += roots + [b"", rows[0], rows[1]]
        rng.shuffle(rows)
        pat = [word(1 + rng.randrange(4)) for _ in range(6)]
        pat += [r[:3] for r in roots if r] + [pat[0]]
        yield f"random {i}", rows, pat


def literal_hits(data, patterns):
    """Enumerate each pattern independently, advancing one byte on a hit."""
    result = []
    for number, word in enumerate(patterns):
        p = data.find(word)
        while p >= 0:
            result.append((p, p + len(word), number))
            p = data.find(word, p + 1)
    return sorted(result, key=lambda item: (item[1], item[0], item[2]))


def radix_size(records):
    """All nonempty prefixes, and the subset retained as explicit nodes."""
    last, total = b"", 0
    nodes = {b"", *records}
    for r in sorted(records):
        common = 0
        while common < min(len(last), len(r)) and last[common] == r[common]:
            common += 1
        total += len(r) - common
        nodes.add(r[:common])
        last = r
    return total, len(nodes)


def archive_checks(codec, records, label, **opts):
    supplied = records.copy()
    blob = codec.encode(supplied, **opts)
    check(supplied == records, label, "input changed")
    check(type(blob) is bytes, label, "output must be bytes")
    a = codec.Archive(blob)
    n = len(records)
    check(len(a) == n and list(a) == records, label, "iteration")
    for i in reversed(range(n)):
        check(a[i] == records[i] == a[i - n], label, "index", i)
    rejects(IndexError, lambda: a[n], label, "upper bound")
    rejects(IndexError, lambda: a[-n - 1], label, "lower bound")
    check(list(a) == records, label, "repeated iteration")
    return a


def matcher_checks(m, data, patterns, totals, label, frequencies):
    hits = literal_hits(data, patterns)
    for _, _, ident in hits:
        frequencies[ident] += 1
    check(list(m.finditer(data)) == hits, label, "ordered occurrences")
    state, count = m.step(0, data)
    check(m.count(data) == count == len(hits), label, "match count")
    totals.occurrences += count
    n = len(data)
    if n <= 8:
        cuts = range(n + 1)
    elif n <= 256:
        cuts = sorted({0, 1, n // 2, n - 1, n})
    else:
        cuts = [n // 2]
    for cut in cuts:
        s, first = m.step(0, data[:cut])
        check(m.step(s, b"") == (s, 0), label, "empty step", cut)
        end, second = m.step(s, data[cut:])
        suffix = [h for h in hits if h[1] > cut]
        check(end == state and first + second == count and second == len(suffix),
              label, "split count or state", cut)
        check(list(m.find_from(s, data[cut:], offset=cut)) == suffix,
              label, "split occurrences", cut)
        totals.cuts += 1
    return len(hits)


def panel(label, records, patterns, totals):
    a = archive_checks(prefix, records, (label, "prefix"))
    front = archive_checks(frontcode, records, (label, "frontcode"))
    rev = archive_checks(frontcode, records, (label, "reversed frontcode"), reverse=True)
    check((a.edge_bytes, a.nodes) == radix_size(records), label, "radix shape")
    check(a.raw_bytes == sum(map(len, records)), label, "expanded size")
    check(a.max_length == max(map(len, records), default=0), label, "longest row")
    for i, row in enumerate(records):
        check(a.length(i) == len(row) == a.length(i-len(records)), label, "record length", i)
    rejects(IndexError, lambda: a.length(len(records)), label, "positive length bound")
    rejects(IndexError, lambda: a.length(-len(records)-1), label, "negative length bound")
    m = Matcher(patterns.copy())
    frequencies = [0] * len(patterns)
    counts = [matcher_checks(m, r, patterns, totals, (label, i), frequencies)
              for i, r in enumerate(records)]
    check(a.counts(m) == counts, label, "counts per record")
    check(a.count(m) == sum(counts), label, "total count")
    slp = phrases.Archive(phrases.encode(records, width=3))
    for j, data in enumerate((records, a, front, rev, slp)):
        check(histogram.counts(data, m) == frequencies, label, "per-pattern counts", j)
        totals.histograms += 1
    needles = {b"", b"\0", b"\xff\0", b"absent\xfd", *patterns}
    for r in records[:4] + records[-2:]:
        needles.update((r, r[:-1], r[:len(r) // 2], r[-5:], r + b"\0"))
    for needle in sorted(needles):
        exact = [i for i, r in enumerate(records) if r == needle]
        starts = [i for i, r in enumerate(records) if r.startswith(needle)]
        contains = [i for i, r in enumerate(records) if needle in r]
        check(a.lookup(needle) == exact, label, "lookup", len(needle))
        check(a.starts(needle) == starts, label, "starts", len(needle))
        check(a.contains(needle) == contains, label, "contains", len(needle))
        totals.queries += 3
    totals.panels += 1
    totals.records += len(records)
    totals.size += sum(map(len, records))


def incoming_states(totals):
    """Many different entry states reach one common literal in a grammar."""
    starts = [bytes((i,)) for i in range(1, 33)]
    number = len(starts)
    for length in (8, 9, 10, 4097):
        body = (b"ababaaba" + b"|" * (length-8))
        patterns = [s + body[:8] for s in starts] + [b"aba", b"aab", b"a", b"aba", b"\x01ab"]
        width = max(map(len, patterns))
        parts = [[s, body] for s in starts] + [[starts[2], body], [starts[2], body]]
        data = phrases.Archive(phrases.encode_parts(parts))
        m = Matcher(patterns)
        expected = [0] * len(patterns)
        for row in parts:
            for _, _, ident in literal_hits(b"".join(row), patterns):
                expected[ident] += 1
        info = histogram.profile(data, m)
        check(info["counts"] == expected, "shared literal histogram", length)
        # One pair per distinct prefix, another per root and one per
        # distinct state at the shared literal. Duplicated roots add weight.
        size = 3 * number
        scanned = number + length + (number - 1) * min(width - 1, length)
        suffix = number + (width if length >= width else length * number)
        check(info["entries"] == size and info["bytes_scanned"] == scanned and
              info["suffix_bytes"] == suffix, "shared literal work", length, info)
        check(histogram.counts(data, m, max_entries=size) == expected, "exact histogram limit")
        for cap in (0, 1, size-1):
            rejects(MemoryError, lambda: histogram.counts(data, m, max_entries=cap),
                    "per-pattern cache", cap)
        totals.histograms += 1


def crossing(prefix, Matcher):
    """Nested terminals, branch boundaries and misleading payload adjacency."""
    depth = 1103
    deep = [b"a" * j for j in range(depth, 0, -1)] + [b"", b"a" * 783]
    long = b"a" * 4096
    periodic = [b"ab" * j + b"!" for j in range(128, 0, -1)] + [b"ab" * 129 + b"xy"]
    examples = [
        (deep, [b"a", b"a" * 31, b"a" * 552, b"a" * depth, b"a" * 91 + b"b"]),
        ([long + b"x", long + b"y"], [long + b"a", long + b"y", long[73:] + b"x"]),
        (periodic, [b"ba" * 31 + b"b!", b"ab" * 65 + b"x", b"ab" * 130,
                    b"ba" * 92 + b"bxy", b"ab" * 63, b"!ab"]),
        ([b"xxab", b"xxcd", b"xyabc", b"xydef", b"xxab", b"xxcdef", b"x"],
         [b"abcd", b"abcdef", b"abc", b"xy", b"xcd", b"cde", b"def", b"xabc"]),
    ]
    # Probe both sides of the short-needle cutoff. In each case several
    # long partial matches fail before a final success across an edge.
    for width in (63, 64, 65, 66, 127, 129):
        base = (b"abacaba" * 49)[:2*width+7]
        stem = base + base[:width//2] + b"a" * (width+1)
        records = [stem + tail for tail in (b"z", b"y", b"y/1", b"y/2", b"z")]
        records.extend((base, base + b"q", stem[:-2] + b"b"))
        needles = [stem[-(width-1):] + c for c in (b"y", b"b", b"!", b"z")]
        needles.extend((stem[3:3+width], stem[-(width-3):] + b"y/2", b"a" * width))
        examples.append((records, needles))
    checked = 0
    for records, needles in examples:
        a = prefix.Archive(prefix.encode(records))
        check((a.edge_bytes, a.nodes) == radix_size(records), "nested radix shape")
        for needle in needles:
            check(a.contains(needle) == [i for i, r in enumerate(records) if needle in r],
                  "crossing substring", len(records), len(needle))
            check(a.starts(needle) == [i for i, r in enumerate(records) if r.startswith(needle)],
                  "crossing prefix", len(records), len(needle))
            check(a.lookup(needle) == [i for i, r in enumerate(records) if r == needle],
                  "crossing equality", len(records), len(needle))
            checked += 3
        if records is deep:
            check(a[0] == deep[0] and a[-1] == deep[-1], "nested access")
            m = Matcher([b"a", b"aa", b"aaaaa", b"aa", b"aaaab"])
            expected = [n + 2*max(0, n-1) + max(0, n-4) for n in map(len, records)]
            check(a.counts(m) == expected and a.count(m) == sum(expected), "nested counts")
    return checked


def filters(Matcher):
    """Put verified hits on either side of a candidate block boundary."""
    class Narrow(Matcher):
        _BLOCK = 63

    class Sparse(Narrow):
        _MAX_ROWS = 0

    tested = 0
    for width in (2, 3, 8, 19, 32):
        words = [bytes(i*(j+1) % 251 for j in range(width)) for i in range(37)]
        patterns = words + [words[0], words[13]]
        left = words[1][:-1]
        data = bytearray(b"\xff" * 803)
        data[0] = words[1][-1]
        for pos, word in ((62, words[13]), (126, words[18]), (190, words[25]),
                          (299, words[0][:1] + words[8][1:]), (803-width, words[0])):
            data[pos:pos+width] = word
        for dense in (False, True):
            if dense:
                data[378:580] = b"\0" * 202
            right = bytes(data)
            hits = literal_hits(right, patterns)
            suffix = [h for h in literal_hits(left+right, patterns) if h[1] > len(left)]
            for cls in (Narrow, Sparse):
                m = cls(patterns)
                check(list(m.finditer(right)) == hits and m.count(right) == len(hits),
                      "candidate filter", width, dense)
                state, _ = m.step(0, left)
                check(m.step(state, right)[1] == len(suffix), "filter chunk count", width)
                check(list(m.find_from(state, right, offset=len(left))) == suffix,
                      "filter chunk positions", width)
                tested += 1
    return tested


def streams(Matcher, totals):
    """Stress the fast paths with real boundary hits and fallback matches."""
    class Sparse(Matcher):
        _MAX_ROWS = 0

    anchors = [b"ab/" + bytes((i,)) for i in range(17)] + [b"ab/\x04"]
    small = [b"aba", b"ba", b"bab", b"ab", b"aba", b"ababc"]
    long = b"ab" * 128 + b"a"
    cases = [
        (anchors, b"ab/", b"\x04" + b"o" * 337 + b"ab/\x0fab/\x14ab/"),
        (anchors, b"ab", b"/\x00" + b"ab/\x04" * 117),
        (small, b"xxabab", b"abc" + b"x" * 407 + b"aba"),
        (small, b"a", b"ba" * 181),
        ([b"aa", b"aaa", b"aa"], b"a", b"a" * 223),
        ([b"abcde", b"abcde"], b"abcd", b"e" + b"abcde" * 60 + b"ab"),
        ([long, b"aba", long], long[:-1], b"a" + b"x" * 2280 + long),
    ]
    for engine in (Matcher, Sparse):
        for i, (patterns, left, right) in enumerate(cases):
            m = engine(patterns)
            hits = literal_hits(left + right, patterns)
            suffix = [h for h in hits if h[1] > len(left)]
            check(list(m.finditer(left + right)) == hits, "stream enumeration", i)
            check(m.count(left + right) == len(hits), "stream total", i)
            s, _ = m.step(0, left)
            state = s
            for b in right:
                state, _ = m.step(state, bytes((b,)))
            check(m.step(s, right) == (state, len(suffix)), "stream suffix", i)
            check(list(m.find_from(s, right, offset=len(left))) == suffix, "stream hits", i)
            for motif in (b"", right[:3], b"ab", b"aba", b"a"):
                for n in (0, 1, 2, 37):
                    literal = left + motif * n
                    expected = sum(end > len(left) for _, end, _ in literal_hits(literal, patterns))
                    new_state = m.step(0, literal)[0]
                    check(m.repeat(s, motif, n) == (new_state, expected), "repetition", i, n)
                    totals.repetitions += 1
            totals.streams += 1
        # The suffix state is stationary after the first three copies.
        m = engine([b"a", b"aa", b"aaa", b"aaa"])
        n = (1 << 33) + 7
        check(m.repeat(0, b"a", n) == (m.step(0, b"aaa")[0], 4*n - 5), "wide repeat")
        totals.repetitions += 1


def damaged(codec, name):
    """Every truncation and one-bit mutation of a small valid encoding."""
    blob = codec.encode([b"ab", b"a", b"a", b"b", b"\0", b""])
    for k in range(len(blob)):
        rejects(ValueError, lambda: codec.Archive(blob[:k]), name, "truncation", k)
        for bit in range(8):
            bad = blob[:k] + bytes((blob[k] ^ (1 << bit),)) + blob[k + 1:]
            rejects(ValueError, lambda: codec.Archive(bad), name, "bit", k, bit)
    for tail in (b"\0", b"tail", blob):
        rejects(ValueError, lambda: codec.Archive(blob + tail), name, "tail")
    return 9 * len(blob) + 3


def seal(payload):
    return payload + struct.pack("<I", binascii.crc32(payload))


def structural(prefix, frontcode):
    """Pack tiny independent witnesses. Restore each CRC before opening."""
    rows = [(0, 0, 1, 6), (0, 1, 3, 5), (1, 2, 3, 5),
            (2, 3, 4, 4), (2, 4, 5, 5), (0, 5, 6, 6)]
    order = [1, 3, 4, 0, 2, 5]
    labels = b"abacz"

    def pack(nodes=rows, ordinals=order, data=labels):
        head = struct.pack("<4sIII", b"PFX1", 6, 6, 5)
        directory = b"".join(struct.pack("<IIII", *row) for row in nodes)
        return head + directory + struct.pack("<6I", *ordinals) + data

    valid = pack()
    expected = [b"aba", b"", b"abc", b"a", b"a", b"z"]
    check(list(prefix.Archive(seal(valid))) == expected, "independent PFX1 fixture")
    check(prefix.encode(expected) == seal(valid), "PFX1 wire layout")
    bad = [b"OLD!" + valid[4:], valid[:-1], valid + b"\0", pack(data=b"abaca"),
           pack(data=b"abac\0"), pack(ordinals=[1, 4, 3, 0, 2, 5]),
           pack(ordinals=[1, 3, 4, 0, 2, 6]), pack(ordinals=[1, 3, 4, 0, 2, 2])]
    for row, field, value in [(0, 0, 1), (0, 1, 1), (0, 3, 5), (1, 0, 1),
                              (1, 1, 0), (1, 2, 0), (2, 3, 6), (3, 0, 1),
                              (3, 3, 3), (4, 1, 6), (5, 2, 5), (5, 2, 7)]:
        nodes = [list(r) for r in rows]
        nodes[row][field] = value
        bad.append(pack(nodes))
    for i, payload in enumerate(bad):
        rejects(ValueError, lambda: prefix.Archive(seal(payload)), "PFX1 structure", i)

    def front(kind, count, payload):
        return seal(struct.pack("<4sIIQB", b"FCD1", 1, count, len(payload), kind) + payload)

    examples = [
        (0, b"abcd", [b"ab", b"cd"]),
        (1, b"\x00\x01b", [b"", b"b"]),
        (2, b"\x01\x01a\x01\x01b", [b"a", b"ab"]),
        (2, b"\x81\x01\x00\x01\x01a\x01\x01b", [b"ab", b"a", b"ab"]),
        (3, b"xyz", [b"xyz"] * 3),
    ]
    for length, varint in [(127, b"\x7f"), (128, b"\x80\x01"), (16383, b"\xff\x7f"),
                           (16384, b"\x80\x80\x01")]:
        base = b"x" * length
        examples.append((2, b"\x01" + varint + base + varint + b"\x01z", [base, base + b"z"]))
    for kind, payload, words in examples:
        for tag, data in [(kind, payload), (kind + 4, zlib.compress(payload))]:
            ordinary = front(tag, len(words), data)
            reverse = seal(b"FCR1" + ordinary[4:-4])
            check(list(frontcode.Archive(ordinary)) == words, "independent FCD1 fixture", tag)
            check(list(frontcode.Archive(reverse)) == [w[::-1] for w in words],
                  "independent FCR1 fixture", tag)
    broken = [
        (8, 1, b""), (0, 0, b""), (0, 129, b""), (0, 2, b"abc"),
        (1, 1, b"\x80"), (1, 1, b"\x80\x00"), (1, 1, b"\x02a"),
        (2, 2, b"\x01\x01a\x02\x01b"), (2, 2, b"\x01\x01b\x00\x01a"),
        (2, 2, b"\x81\x00\x02\x01a\x01\x01b"), (2, 2, b"\x81\x00\x00\x01a\x01\x01b"),
        (4, 2, b"abc"), (4, 2, zlib.compress(b"ab")[:-1]), (4, 2, zlib.compress(b"ab") + b"\0"),
    ]
    for i, args in enumerate(broken):
        rejects(ValueError, lambda: list(frontcode.Archive(front(*args))), "FCD1 structure", i)
    base = b"shared/" * 8

    def shared(size, data):
        header = struct.pack("<4sIII", b"FCP1", 1, size, len(data))
        return seal(header + data + struct.pack("<IQB", 2, 2, 0) + b"ab")

    compressed = zlib.compress(base)
    for raw in (base, compressed):
        ordinary = shared(len(base), raw)
        reverse = seal(b"FCS1" + ordinary[4:-4])
        words = [base + b"a", base + b"b"]
        check(list(frontcode.Archive(ordinary)) == words, "independent FCP1 fixture")
        check(list(frontcode.Archive(reverse)) == [w[::-1] for w in words], "FCS1 fixture")
    rows = [bytes((i,)) + base for i in range(129)]
    check(frontcode.encode(rows, reverse=True)[:4] == b"FCS1", "shared suffix coverage")
    archive_checks(frontcode, rows, "shared suffix", reverse=True)
    invalid = [(0, b""), (1, b"ab"), (len(base) + 1, compressed), (len(base), compressed[:-1])]
    for i, (size, data) in enumerate(invalid):
        rejects(ValueError, lambda: frontcode.Archive(shared(size, data)), "FCP1 structure", i)
    return len(bad) + len(broken) + len(invalid)


def run() -> None:
    totals = Totals()
    for label, records, patterns in cases():
        panel(label, records, patterns, totals)
    incoming_states(totals)
    streams(Matcher, totals)
    totals.streams += filters(Matcher)
    totals.queries += crossing(prefix, Matcher)
    for codec in (prefix, frontcode):
        rejects(TypeError, lambda: codec.encode([b"a", "b"]), "non-byte record")
        rejects(TypeError, lambda: codec.Archive(""), "non-byte archive")
    rejects(ValueError, lambda: Matcher([b"valid", b""]), "empty pattern")
    rejects(TypeError, lambda: Matcher(["text"]), "non-byte pattern")
    empty = Matcher([])
    rejects(ValueError, lambda: empty.step(1, b""), "bad state")
    rejects(TypeError, lambda: empty.step(True, b""), "boolean state")
    rejects(TypeError, lambda: empty.step(0, "text"), "non-byte data")
    rejects(ValueError, lambda: empty.repeat(0, b"ab", -1), "negative copies")
    m = Matcher([b"aba", b"ba", b"aba"])
    s, _ = m.step(0, b"ab")
    check(list(m.find_from(s, b"a")) == [(-2, 1, 0), (-2, 1, 2), (-1, 1, 1)],
          "cross-boundary negative starts")
    totals.corrupt += damaged(prefix, "prefix")
    totals.corrupt += damaged(frontcode, "frontcode")
    totals.corrupt += structural(prefix, frontcode)
    print("differential", totals)


if __name__ == "__main__":
    run()
