"""Differential checks for compiled searches and bounded document reuse."""
from itertools import product
from random import Random
import re
import sys
import unittest
from unittest.mock import patch

from speedups import _search
from speedups._search import Hit, Search, SearchStats, compile_auto


def signature(match):
    indices = range(match.re.groups + 1)
    return (tuple(match.span(i) for i in indices), tuple(match.group(i) for i in indices),
            tuple(match.re.groupindex.items()), match.lastindex, match.lastgroup)


def answer(pattern, docs):
    return tuple(tuple(signature(m) for m in pattern.finditer(doc)) for doc in docs)


def bounded(m):
    if m is not None:
        return signature(m), m.pos, m.endpos


class CompileTests(unittest.TestCase):
    def compare(self, source, text, flags=0, changed=True):
        old, new = re.compile(source, flags), compile_auto(source, flags)
        self.assertIs(type(new), re.Pattern)
        self.assertEqual((new.groups, new.groupindex, new.flags), (old.groups, old.groupindex, old.flags))
        self.assertEqual(new.pattern != source, changed, source)
        self.assertEqual(compile_auto(old).pattern, new.pattern)
        n = len(text)
        for pos, end in ((0, n), (0, n//2), (1, n), (-1, 1), (n//2, n+3), (n, 0), (n, n)):
            args = text, pos, end
            context = source, text, pos, end
            self.assertEqual(old.findall(*args), new.findall(*args), context)
            self.assertEqual(tuple(map(bounded, old.finditer(*args))),
                             tuple(map(bounded, new.finditer(*args))), context)
            for f in ("match", "fullmatch", "search"):
                self.assertEqual(bounded(getattr(old, f)(*args)), bounded(getattr(new, f)(*args)), context)
        self.assertEqual(old.split(text), new.split(text))
        sub = lambda m: m[0] + m[0]
        self.assertEqual(old.subn(sub, text), new.subn(sub, text))

    def test_groups_overlaps_and_windows(self):
        for pattern, text in (
            (r"(?<!b)aa(?P<tail>a?)", "baaa baa aaa"),
            (r"(?<=:)(?!XX)(?=(?P<all>ID-(\d+)))ID(?P<empty>)", ":ID-42 ID-9 :ID-7"),
            (r"(?<=([ab]))(?<!b)cat\1", "acata bcatb acatz"),
            (r"(?=(a|aa))a\1?", "aaabaa"),
            (r"(?=(?P<x>z)?a)a(?(x)b|c)", "ac zab"),
            (r"(?=a)ab(?#ignored)+", "ab a abbbb"),
            (r"(?=a)abc|a|(?P<empty>)", "abc ab a"),
            (r"\bword(?P<n>[0-9]+)?\b", "word1 word xword βword"),
            (r"\Bzz", "zzz zz  aazz"),
            (r"(?=[\])])\](\()?", "]( ] [ ]("),
            (r"(?=K)K\x41\u03a9\U0001f600", "KAΩ😀 K"),
            (r"(?<!x)\ud800\udfff", "x\ud800\udfff \ud800\udfff"),
            (r"(?=a)"+"a"*65+r"(?P<k>.)?", "a"*135),
            (rb"(?<!!)\]\(([^#()\s]*)(?:#[^)]*)?\)", b"!](a) ](a#z) ]()"),
            (rb"(?=\x00)\x00\+\?(\xff)?", b"!\0+?\xff \0+?"),
        ):
            self.compare(pattern, text)
        self.compare(r"^KEY:(\d*)", "KEY:1\nKEY:2 KEY:3\n", re.M)
        self.compare(r"\bword.", "βword\n word2", re.ASCII | re.DOTALL)

    def test_conservative_fallback_and_invalid_input(self):
        for source, flags in (
            (r"\Aplain", 0), (r"^plain", 0), (r"plain", 0), ("", 0), (r"(?=a)", 0),
            (r"(?=a)[ab]", 0), (r"(?=a)a?", 0), (r"(?=a)a(?#comment){2}", 0),
            (r"(?=(?i:a))a", 0), (r"(?=(a)\1)aa", 0), (r"(?=a)a", re.I),
            (r"(?=a) a # skipped", re.X), (r"(?x)(?=a) a", 0),
            (r"\b\N{LATIN SMALL LETTER A}", 0), (rb"(?=a)a", re.LOCALE),
        ):
            original = re.compile(source, flags)
            self.assertIs(compile_auto(original), original)
            self.compare(source, b"a aa" if type(source) is bytes else "a aa plain", flags, False)
        for source, flags in (("(", 0), (r"(?<=a+)a", 0), (rb"(?=a)\u00ff", 0),
                              (re.compile("x"), re.M), (rb"x", re.U), ("x", re.L)):
            with self.assertRaises((ValueError, re.error)) as err:
                re.compile(source, flags)
            for method in (compile_auto, Search):
                with self.assertRaises(type(err.exception)):
                    method(source, flags)

    def test_exhaustive_short_text_and_bytes(self):
        docs = tuple("".join(s) for n in range(7) for s in product("ab:", repeat=n))
        for head in (r"\b", r"\B", r"(?<!b)", r"(?<=:)(?!ab)", r"(?=(a.))(?<!b)"):
            for tail in ("", r"(b)?", r"(?:ab|a)", r"|b?"):
                source = head+"aa"+tail
                self.assertEqual(answer(compile_auto(source), docs), answer(re.compile(source), docs))
        for n in range(256):
            token = bytes([n])
            source = rb"(?<!X)" + re.escape(token) + rb"(.?)"
            self.compare(source, b"X"+token+token+b" "+token)


class SearchTests(unittest.TestCase):
    def test_immutable_hits(self):
        pattern = r"(?<=:)(?=(?P<all>ID(?:-(\d+))?))ID(?P<tail>X?)"
        docs = (":ID-42 :ID", ":ID-42 :ID", "", "ID")
        item = Search(re.compile(pattern), verify=True)
        result = item.apply(docs)
        self.assertEqual(result, answer(re.compile(pattern), docs))
        self.assertIs(type(result), tuple)
        self.assertTrue(all(type(row) is tuple for row in result))
        self.assertIs(type(result[0][0]), Hit)
        first, second = result[0]
        self.assertEqual(first.spans, ((1, 3), (1, 6), (4, 6), (3, 3)))
        self.assertEqual(first.values, ("ID", "ID-42", "42", ""))
        self.assertEqual(first.names, (("all", 1), ("tail", 3)))
        self.assertEqual((first.lastindex, first.lastgroup), (3, "tail"))
        self.assertEqual(second.spans[2], (-1, -1))
        self.assertIsNone(second.values[2])
        with self.assertRaises(AttributeError):
            first.lastindex = 9
        item.clear()
        self.assertEqual(result, answer(re.compile(pattern), docs))

    def test_eviction_by_value_and_empty_hits(self):
        # Accessing A again protects A. C evicts B, even when B has no matches.
        a, b, c = b"a"+b"."*500, b"none", b"abc"
        copy_a = bytes(bytearray(a))
        for strategy in ("auto", "reuse"):
            engine = Search(rb"\ba", strategy=strategy, capacity=2)
            self.assertEqual(engine.apply(()), ())
            docs = a, b, copy_a, c
            old = engine.apply(docs)
            self.assertEqual(old, answer(re.compile(rb"\ba"), docs))
            before = engine.stats
            self.assertEqual(before, SearchStats(4, 1, 3, 2, 2))
            engine.apply((a, b, b))
            self.assertEqual(engine.stats, (7, 3, 4, 2, 2))
            self.assertEqual(before.hits, 1)
            with self.assertRaises(AttributeError):
                before.hits = 10
            self.assertIsNone(engine.clear())
            engine.clear()
            self.assertEqual(engine.stats, (0, 0, 0, 0, 2))
            self.assertEqual(engine.apply(docs), old)

    def test_uncached_modes(self):
        for engine in (Search("x", capacity=0), Search("x", strategy="direct", verify=True)):
            self.assertEqual(engine.apply(("x", "x")), answer(re.compile("x"), ("x", "x")))
            self.assertEqual(engine.stats[:4], (2, 0, 2, 0))
        for source, flags in ((rb"\w+", re.L), (rb"(?L:\w+)", 0), (rb"(?iL:\w+)", 0)):
            engine = Search(source, flags)
            docs = (b"a\xff",)*3
            self.assertEqual(engine.apply(docs), answer(re.compile(source, flags), docs))
            self.assertEqual(engine.stats[:4], (3, 0, 3, 0))

    def test_validation_and_atomic_rejection(self):
        class Derived(str):
            pass

        class Batch(tuple):
            pass

        for field, values in (("verify", (0, 1, None)), ("capacity", (True, 2.0, None)),
                              ("strategy", (b"auto", Derived("auto"), None))):
            for value in values:
                with self.assertRaises(TypeError):
                    Search("x", **{field: value})
        for kwargs in ({"capacity": -1}, {"strategy": "unknown"}):
            with self.assertRaises(ValueError):
                Search("x", **kwargs)
        for source in (Derived("x"), bytearray(b"x"), None):
            with self.assertRaises(TypeError):
                Search(source)
        item = Search("x", capacity=1)
        held = item.apply(("x",))
        for bad in ("x", ["x"], Batch(("x",)), (Derived("x"),), ("z", b"x"), ("z", None)):
            with self.assertRaises(TypeError):
                item.apply(bad)
            self.assertEqual(item.stats, (1, 0, 1, 1, 1))
        self.assertEqual(item.apply(("x",)), held)
        self.assertEqual(item.stats.hits, 1)
        with self.assertRaises(TypeError):
            Search(b"x").apply((memoryview(b"x"),))

    def test_failure_reentry_and_verified_hits(self):
        engine = Search("x", verify=True)
        held = engine.apply(("x",))
        with patch.object(_search, "_agrees", return_value=False) as verify:
            with self.assertRaises(AssertionError):
                engine.apply(("x",))
            verify.assert_called_once()
        self.assertEqual(engine.stats, (1, 0, 1, 0, 128))

        def interrupt(*args):
            with self.assertRaises(RuntimeError):
                engine.clear()
            with self.assertRaises(RuntimeError):
                engine.apply(())
            raise KeyboardInterrupt

        with patch.object(_search, "_scan", side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                engine.apply(("y",))
        self.assertEqual(engine.apply(("x",)), held)
        with patch.object(_search, "_promote", return_value=re.compile("wrong")):
            incorrect = Search("x", verify=True)
        with self.assertRaises(AssertionError):
            incorrect.apply(("empty", "x"))
        self.assertEqual(incorrect.stats, (0, 0, 0, 0, 128))

    def test_interleaved_churn(self):
        rng = Random(70391)
        for source in (r"(?<!x)(?=ab)ab(?P<end>a?)", rb"(?=(?P<t>a?))", r"^a.*?$"):
            old = re.compile(source, re.M)
            pool = ["".join(rng.choices("xaba\n", k=n)) for n in range(13)]
            if type(source) is bytes:
                pool = [text.encode() for text in pool]
            engines = [Search(source, re.M, strategy=mode, capacity=3, verify=mode != "direct")
                       for mode in ("auto", "reuse", "direct")]
            for i in range(45):
                docs = tuple(rng.choices(pool, k=i%8))
                expected = answer(old, docs)
                for engine in engines:
                    self.assertEqual(engine.apply(docs), expected)
                    self.assertLessEqual(engine.stats.size, 3)
                if i % 5 == 0:
                    engines[i%3].clear()

    @unittest.skipUnless(sys.implementation.name == "cpython", "uses CPython reference counts")
    def test_eviction_and_clear_release_inputs(self):
        raw = bytes(bytearray(b"x"*4097))
        engine = Search(b"y", capacity=1)
        before = sys.getrefcount(raw)
        for action in (lambda: engine.apply((b"z",)), engine.clear):
            engine.apply((raw,))
            self.assertGreater(sys.getrefcount(raw), before)
            action()
            self.assertEqual(sys.getrefcount(raw), before)


if __name__ == "__main__":
    unittest.main()
