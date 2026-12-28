"""Use only synthetic documents, temporary workloads and artificial ticks."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count, permutations, product
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial as t
import patterns as p
import preflight as pf
import tables


def check(ok):
    if not ok:
        raise AssertionError("guard study self-test")


def fails(fn):
    try:
        fn()
    except (ValueError, re.error, FileExistsError):
        return
    raise AssertionError("missing rejection")


def manual(spec, text):
    # Try each start separately. Keep the original document around the suffix.
    marker, unless, suffix = spec
    end = 0
    pattern = re.compile(suffix)
    for i in range(len(text)):
        if i < end or text[i:i+len(marker)] != marker:
            continue
        if i >= len(unless) and text[i-len(unless):i] == unless:
            continue
        match = pattern.match(text, i+len(marker))
        if match is not None:
            end = match.end()
            spans = ((i, end),) + tuple(match.span(j) for j in range(1, pattern.groups+1))
            yield (spans, text[i:end], match.groups(), tuple(match.groupdict().items()),
                   tuple(match.re.groupindex.items()), match.lastindex, match.lastgroup)


def compare(spec, docs):
    expected = tuple(tuple(manual(spec, d)) for d in docs)
    for method in p.METHODS:
        answer = p.collect(p.build(method, spec, t.guarded.compile_guarded), docs)
        p.inspect(answer, docs, expected)
    return expected


def edges():
    for spec, text, first in (
        (("aa", "!", ""), "!aaa", (2, 4)),
        (("ab", "!", r"(?P<tail>.{0,7})"), "!ab.a.abz", (6, 9)),
        (("aba", "^", "!"), "ababa!", (2, 6)),
        (("aa", "aa", "a?"), "aaaaa", (0, 3)),
        (("|", ".", r"(?P<miss>a)?(?P<empty>)(b)?"), "|", (0, 1)),
        (("a", "x", r"(?:\b|$)"), "xa a", (3, 4)),
        (("a", "xy", r"(?P<tail>.)?\Z"), "ax", (0, 2)),
    ):
        for as_bytes in (False, True):
            transform = str.encode if as_bytes else str
            all_rows = compare(tuple(map(transform, spec)), (transform(text),))
            check(all_rows[0][0][0][0] == first)
    compare(("✽.[", "🙂", r"(?P<word>\w{0,8})(?:\s(?P<n>[0-9]{1,3}))?"),
            ("🙂✽.[no ✽.[é 19 ✽.[", "", "\0✽.[β", "\ud800✽.["))
    compare((b"\0\xff", b"\\", rb"(\x80{0,4})(?:([A-Z])|())"),
            (b"\\\0\xffA\0\xff\x80Z", b"", b"\0\xff"))
    compare(p.LINK, ("[x](a#b) !](skip) ](page) ](#top) [y](b c)",))
    check(p.reference(*p.LINK).pattern == r"(?<!!)\]\(([^#()\s]*)(?:#[^)]*)?\)")
    docs = tuple("".join(x) for n in range(8) for x in product("ab", repeat=n))
    for spec in product(("a", "aa", "ab", "aba"), ("b", "ab", "aa"),
                        ("", r"a?(?P<k>b)?", r"(?:a|bb)(a{0,2})", r"()$", "^")):
        compare(spec, docs)


def safety():
    docs = ("", " a.3", "aabb", "\0", "\n", "A = a", "aa=", "é", "]2", "aaa3")
    for src in ("", r"\A", r"\b[a-z]{1,4}(\s?)(?:=|$)", r"((?:a|b)?)?()$",
                r"(?P<word>\w{1,2})(?:\.(\d{1,2}))?", r"[^]]{0,8}", r"[\]\-]",
                r"(?:\x41|\000|a{2})", r"\W?(?:a|ab|)a{0,2}\Z"):
        for convert in (str, str.encode):
            suffix = convert(src)
            nodes = pf.Parser(suffix).parse()
            for text in map(convert, docs):
                for i in range(len(text)+1):
                    found = re.compile(suffix).match(text, i) is not None
                    check(pf.accepts(nodes, text, i, [10000]) == found)
    for bad in ("x|y", "a+", "a*", "a{2,}", "x{,7}", "a{129}", "?a", "a??", "(ab){2}",
                "a{0,2}?", "(?i:x)", "(?=x)", "(?P=N)", r"(a)\1", "()" * 7, "(?:ab)?+"):
        fails(lambda: pf.Parser(bad).parse())
    doc = "M" + "a"*20000
    with patch.object(pf, "LIMIT", 128), patch.object(t.jobs, "reference", side_effect=AssertionError):
        fails(lambda: t.jobs.prepare(("M", "q", "a?"*32+"z", (doc,))))
    fails(lambda: t.jobs.prepare(("aa", "!", "", (doc,))))
    fails(lambda: t.jobs.prepare(("M", "!", "a", ("M",))))
    fails(lambda: t.jobs.prepare(("M", "!", b"a", (doc,))))
    check(p.stamp("\ud800\udc00") != p.stamp("\U00010000"))
    check(p.stamp("a") != p.stamp(b"a"))


def schedule():
    from collections import Counter
    orders = t.schedule("mock", "compiled")[1:]
    for col in zip(*orders):
        check(Counter(col) == Counter(dict.fromkeys(p.METHODS, 2)))
    edges = Counter(pair for order in orders for pair in zip(order, order[1:]))
    check(edges == Counter(dict.fromkeys(permutations(p.METHODS, 2), 2)))


SOURCE = r'''
def label():
    return "mock-guard"

def cases(seed):
    def make(prefix):
        return ("aa", "!", r"(?P<key>[a-z]{0,16})([0-9])?()",
                ("."*16400 + prefix + str(seed), "aab", ""))
    return {"ordinary": make("aa"), "adverse": make("!aaa")}
'''


def commands(root):
    apps = root / "applications"
    lock = root / "sources.json"
    files = {}
    for slot, data in (("A", SOURCE), ("CU", SOURCE.replace("aa", "zz")),
                       ("Z", SOURCE.replace("[a-z]{0,16}", "[a-z]+"))):
        target = t.application_path(apps, slot)
        target.parent.mkdir(parents=True)
        target.write_text(data, encoding="ascii")
        files[slot] = target
    small = dict(early=("", 2, 2, 1, 1))
    example = t.jobs.prepare((*p.LINK, ("](m) ](n#frag)", "")), historical=True)
    env = dict(hashseed=t.HASH_SEED, os="mock", arch="mock", python="3.13.1")
    with patch.object(t, "APPS", apps), patch.object(t, "LOCK", lock), \
         patch.object(t.fixtures, "HISTORY", small), patch.object(t.jobs, "history", return_value=example), \
         patch.object(t, "runtime", return_value=env), patch.object(t, "perf_counter_ns", count(1, 19).__next__), \
         redirect_stdout(StringIO()):
        def cli(*args):
            t.main(list(map(str, args)))
        with patch.object(t.jobs, "load_app", side_effect=AssertionError):
            cli("--freeze", "--held-directory", apps)
        cli("--check")
        left, right = root/"left.json", root/"right.json"
        parts = []
        for k in t.PARTS:
            parts.append(root/(k+".json"))
            cli("--measure", "--batch", k, "--out", parts[-1])
        cli("--combine", *parts, "--out", left)
        fails(lambda: cli("--combine", *parts[:-1], "--out", root/"bad.json"))
        env["python"] = "3.15.1"
        cli("--measure", "--out", right)
        fails(lambda: cli("--measure", "--out", right))
        cli("--verify", left, right)
        cli("--replay", left, right)
        body = t.read(left)
        check(body["applications"]["Z"]["reason"] == "quantifier")
        check(body["applications"]["B"] == {"missing": True})
        check(len(body["applications"]["CU"]["jobs"]) == 4)
        report = tables.render([left, right])
        check("2 of 99" in report and "Strictly faster controls" in report)
        fails(lambda: tables.render([right, left]))
        pins = t.lockfile()
        for fault in ("seed", "order", "duplicate", "duration", "bool"):
            bad = deepcopy(body)
            case = bad["history"]["early"]
            if fault == "seed":
                bad["seeds"][0] = 1
            elif fault == "order":
                case["cold"][0].reverse()
            elif fault == "duplicate":
                case["compiled"].append(case["compiled"][-1])
            else:
                case["compiled"][-1][0][1] = 0 if fault == "duration" else True
            fails(lambda: t.verify(bad, pins))
        files["A"].write_text("pass", encoding="ascii")
        fails(lambda: cli("--verify", left))
        left.write_bytes(left.read_bytes().replace(b'"history"', b'"changed"'))
        fails(lambda: t.read(left))


if __name__ == "__main__":
    edges()
    safety()
    schedule()
    with TemporaryDirectory() as path:
        commands(Path(path))
    print("PASS overlap, complete captures, preflight, schedules, batch replay and negative controls")
