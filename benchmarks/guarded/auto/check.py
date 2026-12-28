"""Untimed differential checks against a separately compiled original expression."""

from itertools import product
from pathlib import Path
import random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from literal_first import compile_auto

TOTALS = dict(promoted=0, unchanged=0, documents=0, windows=0)


def need(test, *context):
    if not test:
        raise AssertionError(context)


def compile_pair(source, flags=0, *, promote=True):
    ordinary = re.compile(source, flags)
    new = compile_auto(source, flags)
    need(type(new) is re.Pattern, source)
    need((new.flags, new.groups, new.groupindex) ==
         (ordinary.flags, ordinary.groups, ordinary.groupindex), source)
    changed = new.pattern != ordinary.pattern
    need(changed == promote, source, new.pattern)
    again = compile_auto(ordinary)
    need(again.pattern == new.pattern and (changed or again is ordinary), source)
    TOTALS["promoted" if changed else "unchanged"] += 1
    return ordinary, new


def signature(m, text):
    if m is None:
        return None
    need(m.string is text)
    return (m.pos, m.endpos, m.lastindex, m.lastgroup, m.group(), m.groups(),
            m.groupdict(), tuple(m.span(i) for i in range(m.re.groups+1)))


def stream(pattern, text, i, j):
    return tuple(signature(m, text) for m in pattern.finditer(text, i, j))


def substitution(fn, *args):
    # Older Python releases reject group expansion on memoryview even
    # with the ordinary regex. Compare that outcome too.
    try:
        value = fn(*args)
    except AttributeError as exc:
        if not isinstance(args[1], memoryview):
            raise
        return type(exc), str(exc)
    return type(value), value


def verify(pair, text, thorough=True):
    left, right = pair
    n = len(text)
    TOTALS["documents"] += 1
    endpoints = sorted({-2, 0, 1, n//2, n-1, n, n+2})
    windows = product(endpoints, repeat=2) if thorough else ((0, n), (1, n-1))
    for i, j in windows:
        TOTALS["windows"] += 1
        context = left.pattern, right.pattern, text, i, j
        need(stream(left, text, i, j) == stream(right, text, i, j), *context, "finditer")
        for old, new in ((left.match, right.match), (left.search, right.search),
                         (left.fullmatch, right.fullmatch)):
            need(signature(old(text, i, j), text) == signature(new(text, i, j), text),
                 *context, old.__name__)
        need(left.findall(text, i, j) == right.findall(text, i, j), *context, "findall")
    if not thorough:
        return
    bits = [r"\g<%s>" % k for k in (0, *range(1, left.groups+1), *left.groupindex)]
    replacement = "/".join(bits)
    if type(left.pattern) is bytes:
        replacement = replacement.encode("ascii")
    for limit in (0, 2):
        need(left.split(text, limit) == right.split(text, limit), left.pattern, "split")
        need(substitution(left.sub, replacement, text, limit) ==
             substitution(right.sub, replacement, text, limit),
             left.pattern, "sub")
        need(substitution(left.subn, lambda m: m.expand(replacement), text, limit) ==
             substitution(right.subn, lambda m: m.expand(replacement), text, limit), left.pattern, "subn")


def directed():
    # Includes captures outside the whole match and assertions reading before pos.
    examples = (
        (r"(?<!!)\]\(([^#()\s]*)(?:#[^)]*)?\)", "!](x)](y#z) ](#a)"),
        (r"(?<!@)(?!@@)@(?P<key>[a-z]{1,5})", "@u @@x @a @longword"),
        (r"\bSKU-(?P<num>[0-9]{1,4})\b", "xSKU-1 SKU-24 SKU-0"),
        (r"(?<=[: ])(?<!\\)\$\{(?P<name>\w{1,6})\}", r":${n} \${q} ${foo}"),
        (r"(?=(?P<key>ID:[0-9]{2}))ID:(?P<digit>\d)", "ID:52 ID:34"),
        (r"(?<=([a-z]))(?=(?P<a>abc))a\1?", "xabc yabc aabc"),
        (r"(?=(a|aa))a\1|b", "aabaaa bab"),
        (r"(?=(a))b|(?(1)x|a)", "abab aa"),
        (r"(?!(a))b(?(1)b|a)?", "ba aabb"),
        (r"(?=(?P<outer>x(?P<inner>y?)))x(?(inner)y|z)?", "xy xx xyz"),
        (r"(?<!a)(?<![()])(?=aa)aa(?P<empty>)(b)?", "aaa (aa aaaab"),
        (r"(?<!b)aa", "baaa aaa"),
        (r"(?!#)aba!", "ababa!aba!"),
        (r"(?=a)a(?:)??b", "abbab"),
        (r"(?=a)aa(?#skip)?b", "ab aab aaab"),
        (r"(?=ab?)ab{0,3}?", "a abbb aa"),
        (r"(?=(?:\(|[()a]))a\(b\)", "a(b) xa(b)"),
        (r"(?=[]a()])a", "]abc"),
        (r"(?=[^]])a", "aa]a"),
        (r"(?<=[\]\(\)a])a|(?P<alt>x)", "aa]a(a)x"),
        (r"(?=a)a|(?P<empty>)", "aba"),
        (r"(?=a)a|", ""),
        (r"(?=a)a|", "aaa!"),
        (r"\B_\B", "_ a_b c__x _"),
        (r"(?=\x00)\x00\.\^\$", "\0.^$a\0.^$"),
        (r"(?<!z)AB(?i:c)", "abc ABC ABc"),
        (r"$\n", "aa\n"),
        (r"(?=x)" + "x"*49 + "?", "x"*48),
    )
    for src, text in examples:
        verify(compile_pair(src), text)
        verify(compile_pair(src.encode()), text.encode())
    verify(compile_pair(r"^\[event\](?P<tail>.*?)$", re.M), "[event]s\n[event]two\n")
    verify(compile_pair(r"(?=a.)a", re.S), "a\na\0")
    verify(compile_pair(r"\bcat\b", re.A), "écat catβ")
    verify(compile_pair(r"(?<!雪)🪁\u00e9\U0001f430"), "雪🪁é🐰 🪁é🐰")
    verify(compile_pair(r"\bélan\b"), "xélan élan\u0301 élan")
    verify(compile_pair("(?=\\w)A\ud800"), "aA\ud800")
    pair = compile_pair(b"(?<!\xff)\x00\xfe")
    for text in (b"\xff\0\xfe!\0\xfe", bytearray(b"_\0\xfe"), memoryview(b"x\0\xfe")):
        verify(pair, text)
    if sys.version_info >= (3, 11):
        verify(compile_pair(r"(?=(?>a|b))a(b)++"), "abb aba")


def declined():
    for src, flags in (
        (r"one", 0), (r"^one", 0), (r"\Aone", re.M), (r"(?=x)x", re.I),
        (r"(?=x) x # x", re.X), (r"(?=a)a+", 0), (r"(?=a)a{0,3}", 0),
        (r"(?=a)a(?#ignored)?b", 0), (r"(?=a)[ab]b", 0),
        (r"(?=(a))(?=\1)a\1", 0), (r"(?=a)(?=b)", 0), (r"(?=(?i:a))ab", 0),
        (r"(?=\N{LATIN SMALL LETTER A})ab", 0),
        (r"(?=(?#x)a)ab", 0), (r"(?=a)(a)", 0),
    ):
        verify(compile_pair(src, flags, promote=False), "a abb abc one one")
    for src, flags in ((r"(?<=a+)b", 0), (r"(?=a)ab(", 0), (b"(?=a)b\\", 0),
                       (re.compile("valid"), re.M)):
        def error(fn):
            try:
                fn(src, flags)
            except (re.error, ValueError) as exc:
                return type(exc), str(exc)
            raise AssertionError("invalid source accepted")
        need(error(re.compile) == error(compile_auto), src)


def generated():
    rng = random.Random(173928)
    asserts = (r"(?=a)", r"(?!b)", r"(?<!a)", r"(?<=a)", r"(?=a(b?))",
               r"(?<!(a))", r"(?<=(a))", r"(?=(a|b)?)", r"(?=(?<!b)a)", r"\b", r"\B")
    markers = ("a", "aa", "ab", "b", r"\x61")
    tails = ("", "b?", "(?P<end>b)?", "(?=a)", "(?!b)", "[ab]{1,2}", "|b",
             "|()", r"\b", "$", "(?:b|a)", "(?<!b)", "(?:a)?b{0,2}")
    inputs = tuple("".join(v) for n in range(5) for v in product("ab", repeat=n))
    for _ in range(320):
        src = "".join(rng.choices(asserts, k=rng.randrange(1, 4))) + rng.choice(markers) + rng.choice(tails)
        pair = compile_pair(src)
        for text in inputs:
            verify(pair, text, False)


def capture_stress():
    # Try capture and branch combinations separately. Invalid sources and
    # unchanged expressions are outside this extra promoted-pattern count.
    rng = random.Random(44981)
    starts = (r"(?=(a|ab))", r"(?=([ab])?b?)", r"(?!(ab|c))", r"(?<!(a))",
              r"(?<=([ab]))", r"(?<=([ab])c)", r"\b", r"\B", r"(?<=([)]))",
              r"(?=(?:a|(b)))", r"(?=(?:(a)?|b))", r"(?=(?P<h>ab?)?)",
              r"(?<![])a])", r"(?=(?!b)[()a])", r"(?<=^a)", r"(?=a(?:(b)|c))",
              r"(?<!(?=b)a)", r"(?=b$)", r"(?=a(?=a(b)?))", r"(?=(?<!((?:b)))a)")
    tails = (r"|\1", r"(?(1)b|a)", r"|(?(1)b|a)", r"(?(1)a|)|\1", r"(?(1)b|a)?",
             r"(?:\1|b)?", r"|a(b)|", r"(a|ab)?(?:\1|)", r"(?:\1|a|b){0,2}",
             r"(?:a|b)?", r"|(?:ab|a)", r"()|(b)|", r"(?!b)(?:a|b)")
    markers = ("a", "b", "ab", "aa", r"\x61", r"\141", r"\x62", r"\u0061",
               "a(?#x)?", "aa(?:){0,2}", "ab(?#x)+", "aa(?#x)??")
    texts = ["".join(v) for n in range(6) for v in product("ab", repeat=n)]
    texts.extend(["aabb(aa\n", "ab)abcab", "abacababac", "\0aaaabc", "cabaac"])
    checked = 0
    for _ in range(6000):
        src = "".join(rng.choices(starts, k=rng.randint(1, 4))) + rng.choice(markers) + rng.choice(tails)
        try:
            ordinary = re.compile(src)
        except re.error:
            continue
        changed = compile_auto(ordinary)
        if changed is ordinary:
            continue
        checked += 1
        for text in rng.sample(texts, 16):
            i = rng.choice((0, 1, 2))
            j = len(text) + rng.choice((0, 0, -1))
            need(stream(ordinary, text, i, j) == stream(changed, text, i, j), src, text, i, j)
    need(checked > 0)
    print("PASS extra promoted cases", checked, "windows", 16 * checked)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--stress"]):
        raise SystemExit("usage: check.py [--stress]")
    directed()
    declined()
    generated()
    print("PASS", TOTALS)
    if "--stress" in sys.argv:
        capture_stress()
