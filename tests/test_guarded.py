"""Differential tests of guarded literal prefixes using Python's own re semantics."""
from itertools import product
from random import Random
import re
import unittest

from speedups.guarded import compile_guarded


def control(marker, guard, tail):
    if type(tail) is str:
        s = "(?<!" + re.escape(guard) + ")" + re.escape(marker) + "(?:" + tail + ")"
    else:
        s = b"(?<!" + re.escape(guard) + b")" + re.escape(marker) + b"(?:" + tail + b")"
    return re.compile(s)


def signature(m):
    if m is None:
        return
    return (m.regs, m.group(0), m.groups(), m.groupdict(), m.lastindex, m.lastgroup,
            m.pos, m.endpos)


class GuardedTest(unittest.TestCase):
    def compare(self, marker, guard, tail, docs):
        old = control(marker, guard, tail)
        new = compile_guarded(marker, guard, tail)
        self.assertEqual(new.groups, old.groups)
        self.assertEqual(new.groupindex, old.groupindex)
        self.assertEqual(new.flags, old.flags)
        for doc in docs:
            expected = list(map(signature, old.finditer(doc)))
            actual = list(map(signature, new.finditer(doc)))
            self.assertEqual(actual, expected, (marker, guard, tail, doc))

    def test_small_domains(self):
        words = ["".join(chars) for n in range(8) for chars in product("ab", repeat=n)]
        for marker, guard in product(("a", "b", "aa", "ab", "aba", "bab"), repeat=2):
            for suffix in ("", "a|b", r"(?P<one>a)?(b{0,3})"):
                self.compare(marker, guard, suffix, words)
                self.compare(marker.encode(), guard.encode(), suffix.encode(),
                             [v.encode() for v in words])

    def test_positions_and_overlap(self):
        for text in ("baaaaa", "baabaa aa", "baaabaa", "aaaaa", ""):
            for tail in ("", r"([a-z])?", r"\b", r"(a)\1", r"(?P<v>a)(?P=v)", "$"):
                old, new = control("aa", "b", tail), compile_guarded("aa", "b", tail)
                for i in range(len(text) + 1):
                    for j in range(i, len(text) + 1):
                        for f in ("search", "match", "fullmatch"):
                            self.assertEqual(signature(getattr(old, f)(text, i, j)),
                                             signature(getattr(new, f)(text, i, j)))
                        self.assertEqual(old.findall(text, i, j), new.findall(text, i, j))
                self.assertEqual(old.subn("@", text), new.subn("@", text))
                self.assertEqual(old.split(text), new.split(text))

    def test_escapes_and_literals(self):
        rng = Random(18039)
        for marker, guard in (("](", "!"), ("\n\t", "\\"), ("#", " "), ("🌿", "茶"),
                              ("π", "p"), ("a+a", "(?"), ("é", "e\u0301"), ("\0", "\\x00")):
            docs = ["".join(rng.choices([marker, guard, " ", "0", "Ω", "\n"], k=40))
                    for _ in range(48)]
            self.compare(marker, guard, r"(?P<x>\w{0,3})(?:-(\d+))?", docs)
            self.compare(marker.encode(), guard.encode(), rb"(?P<x>\w{0,3})(?:-(\d+))?",
                         [doc.encode() for doc in docs])
        for n in range(256):
            marker = bytes([n])
            guard = bytes([255-n, n])
            self.compare(marker, guard, b"(.)?", [guard+marker+marker, marker+guard+marker])

    def test_link_extraction(self):
        text = "[start](p) !](pic) [#](sample#a) ![a](x) ](bad [tail](end)"
        # Preserve the exact existing expression, including how it treats images.
        old = re.compile(r"(?<!!)\]\(([^#()\s]*)(?:#[^)]*)?\)")
        new = compile_guarded("](", "!", r"([^#()\s]*)(?:#[^)]*)?\)")
        self.assertEqual(list(map(signature, old.finditer(text))),
                         list(map(signature, new.finditer(text))))
        self.assertEqual(new.findall(text), ["p", "sample", "x", "end"])

    def test_invalid(self):
        for args in (("a", b"x", ""), (None, "", ""), ("a", "b", 0),
                     (bytearray(b"a"), b"b", b""), ("a", "b", b"")):
            with self.assertRaises(TypeError):
                compile_guarded(*args)
        for args in (("", "a", ""), ("a", "", ""), (b"x", b"", b"")):
            with self.assertRaises(ValueError):
                compile_guarded(*args)
        with self.assertRaises(re.error):
            compile_guarded("a", "b", "(")


if __name__ == "__main__":
    unittest.main()
