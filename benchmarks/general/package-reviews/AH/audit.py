"""Differential checks and two cost probes for guarded regular expressions."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
import re
import sys


def load(root):
    spec = spec_from_file_location("guarded_under_test", Path(root) / "speedups" / "guarded.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.compile_guarded


def forms(compile_guarded, marker, guard, suffix):
    def literal(s):
        return s if type(marker) is str else s.encode("ascii")

    start = re.escape(marker)
    behind = literal("(?<!") + re.escape(guard)
    tail = literal("(?:") + suffix + literal(")")
    control = re.compile(behind + literal(")") + start + tail)
    public = compile_guarded(marker, guard, suffix)
    # At this position the preceding marker has already been established.
    skip = literal("(?s:.{%d})" % len(marker))
    compact = re.compile(start + behind + skip + literal(")") + tail)
    for other in (public, compact):
        assert (other.flags, other.groups, other.groupindex) == (
            control.flags, control.groups, control.groupindex)
    return control, public, compact


def record(m):
    if m is None:
        return None
    return (m.regs, m[0], m.groups(), tuple(m.groupdict().items()), m.lastindex,
            m.lastgroup, m.pos, m.endpos)


def results(pattern, doc, lo, hi):
    return tuple(record(m) for m in pattern.finditer(doc, lo, hi))


def window(pattern, doc, lo, hi):
    return (results(pattern, doc, lo, hi), pattern.findall(doc, lo, hi),
            record(pattern.search(doc, lo, hi)), record(pattern.match(doc, lo, hi)),
            record(pattern.fullmatch(doc, lo, hi)))


def check_window(patterns, doc, lo, hi):
    control, *others = patterns
    expected = window(control, doc, lo, hi)
    for other in others:
        got = window(other, doc, lo, hi)
        if got != expected:
            raise AssertionError((other.pattern, doc, lo, hi, expected, got))
    return expected[0]


def variants(*strings):
    yield strings
    yield tuple(s.encode("utf-8") for s in strings)


def periodic(build):
    # Every proper self-overlap over a two-character alphabet including LF.
    pairs = 0
    for width in range(2, 7):
        for chars in product("a\n", repeat=width):
            word = "".join(chars)
            for period in range(1, width):
                if word[period:] != word[:-period]:
                    continue
                for marker, guard, tail, doc in variants(
                        word, "!", r"(?P<n>[0-9])([xy])?", "!" + word + word[-period:] + "7"):
                    patterns = forms(build, marker, guard, tail)
                    # The first marker's guard lies outside the search window.
                    hits = check_window(patterns, doc, 1, len(doc))
                    assert len(hits) == 1 and hits[0][0][0] == (1 + period, len(doc))
                    check_window(patterns, doc, 1, len(doc) - 1)
                    # With an empty suffix the guarded occurrence itself
                    # would consume the start of the next valid match.
                    patterns = forms(build, marker, guard, tail[:0])
                    hits = check_window(patterns, doc, 1, len(doc))
                    assert hits[0][0][0][0] == doc.find(marker, 2)
                    pairs += 1
    print("periodic marker/shift/type combinations", pairs)
    return pairs * 3


def boundaries(build):
    count = 0
    fixtures = (
        ("aa", "aa", "aaaaaa!aaaax"),
        ("aba", "ba", "bababababaxaba"),
        ("[[", "\\", "\\[[[x]][[A]]"),
        ("x\nx", "!", "!x\nx\nx"),
        ("\0.\0", "\\", "\\\0.\0.\0x\0.\0"),
        ("ππ", "π", "ππππππxππ"),
        ("é", "e\u0301", "e\u0301ééxÉé"),
        ("🍃🍃", "!", "!🍃🍃🍃X"),
        ("(?=", "[", "[(?=!(?=xx"),
    )
    suffixes = ("", r"(?P<a>x)?(?(a)x|!)", r"(?s:(?P<item>.))(?P=item)?",
                r"(?i:x)|(?P<v>[A-Z])?", r"(?<=.)\b", r"(?P<end>$)")
    for marker, guard, sample in fixtures:
        for tail in suffixes:
            for m, g, t, doc in variants(marker, guard, tail, sample):
                patterns = forms(build, m, g, t)
                n = len(doc)
                for lo in range(n + 1):
                    for hi in range(lo, n + 1):
                        check_window(patterns, doc, lo, hi)
                        count += 1
                for lo, hi in ((-2, n + 3), (n, 0), (n + 1, n + 1)):
                    check_window(patterns, doc, lo, hi)
                    count += 1
                for method in (lambda p: p.split(doc, maxsplit=2),
                               lambda p: p.subn(lambda x: x[0][::-1], doc)):
                    expected = method(patterns[0])
                    assert all(method(p) == expected for p in patterns[1:])
    raw = forms(build, b"\xff\x00\xff", b"\x80", rb"(?P<byte>[\x00-\xff])?")
    check_window(raw, b"\x80\xff\x00\xff\x00\xff\xfe", 1, 7)
    # Plain dot misses the newline and admits the earlier, blocked marker.
    assert re.search(r"x\nx(?<!!.{3})", "!x\nx\nx").start() == 1
    assert build("x\nx", "!", "").search("!x\nx\nx").start() == 3
    return count + 1


def aliases(build, as_bytes):
    # Fresh, equal marker values are used with two guards and eight suffixes.
    rules = []
    for guard, number in product(("!", "copy!"), range(8)):
        marker = "".join(["[", "["])
        suffix = r"tag%02d(?P<part>[a-z]{1,4})?\]\]" % number
        if as_bytes:
            marker = bytes(bytearray(marker, "ascii"))
            g, t = guard.encode(), suffix.encode()
        else:
            g, t = guard, suffix
        control, public, compact = forms(build, marker, g, t)
        rules.append((marker, g, control, public, compact))
    return rules


def surviving_guards(doc, marker, guards, lo, hi, limit):
    """Return guards that block every literal start, even overlapping starts."""
    blocked = set(guards)
    searches = checks = 0
    pos = lo
    while blocked:
        if searches == limit:
            return set(), searches, checks
        start = doc.find(marker, pos, hi)
        searches += 1
        if start == -1:
            break
        checks += len(blocked)
        blocked = {g for g in blocked if doc.endswith(g, 0, start)}
        pos = start + 1
    return blocked, searches, checks


def batch(rules, docs, lo=0, bounded=False):
    marker = rules[0][0]
    assert all(m == marker for m, *_ in rules)
    unique = {g for _, g, *_ in rules}
    calls = probes = checks = total = 0
    for doc in docs:
        hi = len(doc)
        budget = len(rules) if bounded else None
        blocked, scans, tests = surviving_guards(doc, marker, unique, lo, hi, budget)
        probes += scans
        checks += tests
        for _, guard, control, public, compact in rules:
            expected = results(control, doc, lo, hi)
            assert results(public, doc, lo, hi) == expected == results(compact, doc, lo, hi)
            actual = ()
            if guard not in blocked:
                calls += 1
                actual = results(public, doc, lo, hi)
            assert actual == expected, (guard, doc, expected)
            total += len(actual)
    return len(rules) * len(docs), calls, probes, checks, total


def shared_scan(build):
    docs = (["general notes " * 32 + str(i) for i in range(24)] +
            ["copy![[tag%02daa]] " % i * 8 for i in range(6)] +
            ["unit![[tag%02d]] " % i * 8 for i in range(4)] +
            ["copy![[[tag%02da]]" % i for i in range(2)] +
            ["[[tag00]] [[tag%02dx]]" % i for i in (4, 5)])
    assert len(set(docs)) == len(docs)
    adverse = ["copy![[tag00]] " * 128 + "[[tag01]]"]
    print("alias batch: original scans, retained scans, find calls, guard checks, matches")
    for as_bytes in (False, True):
        rules = aliases(build, as_bytes)
        def encode(seq):
            return tuple(s.encode("ascii") for s in seq) if as_bytes else seq
        regular = batch(rules, encode(docs))
        late = batch(rules, encode(adverse))
        bounded = batch(rules, encode(adverse), bounded=True)
        overlap = batch(rules, encode(["copy![[[tag06a]]"]), 5)
        # Guard checks consist of 6*8*2 + 4*(2+7) + 2*2*2 + 2*2.
        assert regular == (608, 96, 120, 144, 44), regular
        assert batch(rules, encode(docs), bounded=True) == regular
        assert late == (16, 16, 129, 258, 2), late
        assert bounded == (16, 16, 16, 32, 2), bounded
        assert overlap == (16, 16, 2, 4, 2), overlap
        print("bytes" if as_bytes else "text", regular, "late", late,
              "bounded", bounded, "overlap", overlap)


def rejected_cost(build):
    size = 4096
    print("width, blocked starts, literal positions in lookbehind, compact literals, wildcard runs")
    for width in (1, 8, 32, 128):
        marker = "a" * width
        doc = "a" * size
        patterns = forms(build, marker, "a", "")
        hits = tuple(results(p, doc, 0, size) for p in patterns)
        assert hits[0] == hits[1] == hits[2]
        assert len(hits[0]) == 1 and hits[0][0][0][0] == (0, width)
        # The first match consumes width symbols. Every subsequent start
        # with room for the marker has a preceding 'a'.
        rejected = size - 2 * width + 1
        for pattern in patterns:
            assert all(pattern.match(doc, i) is None for i in range(width, size - width + 1))
        print(width, rejected, (width + 1) * rejected, rejected, rejected)


def invalid(build):
    class Text(str):
        pass

    cases = ((TypeError, (Text("aa"), "!", "")),
             (TypeError, ("aa", Text("!"), "")),
             (TypeError, (b"aa", b"!", bytearray())),
             (TypeError, (b"aa", "!", b"")),
             (ValueError, ("", "!", "")), (ValueError, (b"x", b"", b"")),
             (re.error, ("x", "!", "(?P<x>")))
    for error, args in cases:
        try:
            build(*args)
        except error:
            continue
        raise AssertionError(args)
    print("invalid calls", len(cases))


def main(root):
    build = load(root)
    invalid(build)
    windows = periodic(build) + boundaries(build)
    shared_scan(build)
    rejected_cost(build)
    print("PASS", windows, "differential search windows")


if __name__ == "__main__":
    main(*sys.argv[1:])
