"""Independent full-document oracle and revision-boundary checks."""
from collections import Counter
from itertools import product
import random
import unittest
from unittest.mock import patch

from speedups import words
from speedups.words import WordRanking


_ALPHABET = frozenset(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_")


def frequencies(document):
    """Scan bytes directly, without using the implementation's translation or regex."""
    result = Counter()
    start = 0
    for i, value in enumerate(document + b" "):
        if value not in _ALPHABET:
            if start < i and not 48 <= document[start] <= 57:
                result[document[start:i]] += 1
            start = i + 1
    return result


class TestWords(unittest.TestCase):
    def check_gaps(self, old, new):
        # Verify every backoff and partition, even when the cost rule would recount.
        gaps = words._gaps(old, new)
        self.assertLessEqual(len(gaps), 4)
        x = y = 0
        for a, b, p, q in gaps:
            self.assertTrue(x <= a <= b <= len(old))
            self.assertTrue(y <= p <= q <= len(new))
            self.assertEqual(old[x:a], new[y:p])
            for raw, edge in ((old, a), (old, b), (new, p), (new, q)):
                if 0 < edge < len(raw):
                    self.assertNotIn(raw[edge - 1], _ALPHABET)
            x, y = b, q
        self.assertEqual(old[x:], new[y:])

    def stream(self, names, k, documents):
        ranker = WordRanking(vocabulary=names, k=k)
        retained, expected = [], []
        old = None
        for doc in documents:
            if old is not None:
                self.check_gaps(old, doc)
            counts = frequencies(doc)
            totals = [counts[name] for name in names]
            best = tuple(sorted(range(len(names)), key=lambda i: (-totals[i], i))[:k])
            actual = ranker.apply(document=doc)
            self.assertIs(type(actual), tuple)
            self.assertTrue(all(type(v) is int for v in actual))
            self.assertEqual(actual, best)
            # A wrong count need not change the top k immediately.
            self.assertEqual(ranker._cache[1], totals)
            retained.append(actual)
            expected.append(best)
            old = doc
        self.assertIsNone(ranker.clear())
        self.assertEqual(retained, expected)

    def test_validation(self):
        class Names(tuple):
            pass

        class Name(bytes):
            pass

        class Number(int):
            pass

        for names in ([b"a"], b"a", Names((b"a",)), ("a",), (Name(b"a"),),
                      (bytearray(b"a"),), (memoryview(b"a"),), (1,), (None,)):
            with self.assertRaises(TypeError):
                WordRanking(names, 1)
        for k in (None, 1.0, False, True, Number(1)):
            with self.assertRaises(TypeError):
                WordRanking((b"a",), k)
            with self.assertRaises(TypeError):
                WordRanking.from_first(b"a", k)
        for k in (-10**80, -1, 0, 2, 10**80):
            with self.assertRaises(ValueError):
                WordRanking((b"a",), k)
            with self.assertRaises(ValueError):
                WordRanking.from_first(b"a a 00x", k)
        for names in ((), (b"x", b"y", b"x")):
            with self.assertRaises(ValueError):
                WordRanking(names, 1)
        for name in (b"", b"-", b"3", b"3a", b"abc ", b"a\n", b"a.b", b"a\0", b"\x80"):
            with self.assertRaises(ValueError):
                WordRanking((name,), 1)
        for raw in (b"", b"123 9a 3_ \0\xff"):
            with self.assertRaises(ValueError):
                WordRanking.from_first(raw, 1)
        ranker = WordRanking((b"a", b"b"), 1)
        for raw in (None, "a", True, 0, Name(b"b"), bytearray(b"a"), memoryview(b"b")):
            self.assertEqual(ranker.apply(b"b"), (1,))
            with self.assertRaises(TypeError):
                ranker.apply(raw)
            with self.assertRaises(TypeError):
                WordRanking.from_first(raw, 1)
            self.assertEqual(ranker.apply(b"b"), (1,))

    def test_first_document(self):
        raw = b"z9 9Z _ _b AA AA b _a z9 Z 0 43X"
        with patch.object(words, "_counts", wraps=words._counts) as count:
            r = WordRanking.from_first(raw=raw, k=3)
            names = (b"AA", b"Z", b"_", b"_a", b"_b", b"b", b"z9")
            self.assertEqual(r.vocabulary, names)
            self.assertIs(type(r.vocabulary), tuple)
            self.assertIs(r._cache[0], raw)
            self.assertEqual(r.apply(raw), (0, 6, 1))
            self.assertEqual(r.apply(bytes(bytearray(raw))), (0, 6, 1))
            count.assert_called_once_with(raw)
            r.clear()
            self.assertIsNone(r._cache)
            r.apply(raw)
            self.assertEqual(count.call_count, 2)
        with self.assertRaises(AttributeError):
            r.vocabulary = ()
        for _ in range(2):
            r.clear()
        self.assertEqual(r.apply(b"new new new _b"), (4, 0, 1))
        self.assertEqual(r.vocabulary, names)
        self.assertEqual(r.apply(b""), (0, 1, 2))

    def test_ties_and_independent_streams(self):
        names = (b"z", b"b", b"a", b"_")
        first = WordRanking(names, len(names))
        second = WordRanking(tuple(reversed(names)), 2)
        saved = first.apply(b"a b a b")
        self.assertEqual(saved, (1, 2, 0, 3))
        self.assertEqual(second.apply(b"a b a b"), (1, 2))
        self.assertEqual(first.apply(b""), (0, 1, 2, 3))
        first.clear()
        self.assertEqual(second.apply(b"z z a"), (3, 1))
        self.assertEqual(first.apply(b"_"), (3, 0, 1, 2))
        self.assertEqual(saved, (1, 2, 0, 3))

    def test_byte_boundaries(self):
        names = (b"x", b"y", b"xy", b"X", b"x9", b"_", b"_x", b"x_", b"x_y")
        docs = (b"", b"00x X _ 9_ x y 1x9 x9", b"x\xffx\xc3\xa9y", b"_x x_ x_y",
                b"\0x_ 23x_y X 0X 9x9", b"9xy", b"xy", b"xy", b"")
        for k in (1, 3, len(names)):
            self.stream(names, k, docs)
        self.stream(names, 3, (b"." * 192 + b"x" + bytes([b]) + b"y" + b"." * 255
                               for b in range(256)))
        # Exhaust every run of up to four bytes from this mixed alphabet.
        self.stream(names, 4, (b" " * 161 + bytes(run) + b" " * 146
                               for n in range(5) for run in product(b"x_0!", repeat=n)))

    def test_shifted_cuts_and_long_words(self):
        long = b"T" * 16385
        names = (b"a", b"b", b"ab", b"_", long, b"T")
        docs = [long, long + b"b", b"0" + long, b"!" + long, long,
                long[:2000] + b" " + long[2000:], long, b"", b"  ", long]
        for n in (0, 1, 31, 32, 33, 63, 64, 65, 127, 128, 129, 1535, 1536, 1537, 4096):
            before, after = b"." * n, b"!" * (4096 - n)
            docs.extend(before + word + after for word in
                        (b"a b", b"ab", b"0ab", b"_ab", b"ab0", b"", b"a\0b"))
        self.stream(names, 3, docs)

    def test_scattered_edits_and_rewrites(self):
        rng = random.Random(52731)
        names = tuple(b"j%d" % n for n in range(513))
        original = b",".join(rng.choices(names, k=1800))
        revised = b"j0 " + original[8:-6] + b" j2"
        self.assertGreater(len(words._gaps(original, revised)), 1)
        repeated = b"j9 j4 j3!" * 640
        docs = [original, revised, original, repeated, b"xx " + repeated[:-12] + b" j123",
                repeated, original, b"j8 " * 500, original]
        for i in range(80):
            raw = docs[-1]
            for _ in range(1 + i % 4):
                start = rng.randrange(len(raw) + 1)
                end = start + rng.randrange(40)
                insert = rng.choice((b"", rng.randbytes(17), b" ".join(rng.choices(names, k=6))))
                raw = raw[:start] + insert + raw[end:]
            docs.append(raw)
            if i % 17 == 0:
                docs.extend((bytes(bytearray(raw)), b"", original))
        self.stream(names, 9, docs)

    def test_small_edits_skip_unchanged_text(self):
        pad = b" " * 4096
        old = pad + b"untracked" + pad
        renamed = pad + b"other" + pad
        replaced = pad + b"beta beta" + pad
        ranker = WordRanking((b"alpha", b"beta"), 1)
        self.assertEqual(ranker.apply(old), (0,))
        with patch.object(words, "_counts", wraps=words._counts) as count:
            self.assertEqual(ranker.apply(renamed), (0,))
            self.assertIs(ranker._cache[0], renamed)
            self.assertEqual(ranker.apply(replaced), (1,))
            self.assertEqual(ranker.apply(replaced), (1,))
            self.assertEqual(count.call_count, 4)
            self.assertLess(sum(len(c.args[0]) for c in count.call_args_list), len(pad))

    def test_error_recovery(self):
        names = (b"wolf", b"frog", b"hen")
        old = b"." * 2048 + b"wolf wolf hen" + b"." * 2048
        new = old.replace(b"wolf", b"frog")
        ranker = WordRanking(names, 2)
        saved = ranker.apply(old)
        with patch.object(words, "_counts", side_effect=MemoryError):
            with self.assertRaises(MemoryError):
                ranker.apply(b"")
            self.assertEqual(ranker.apply(old), (0, 2))

        apply = words.TopK.apply

        def interrupted(index, edits):
            self.assertTrue(edits)
            apply(index, edits)
            raise KeyboardInterrupt

        with patch.object(words.TopK, "apply", interrupted):
            with self.assertRaises(KeyboardInterrupt):
                ranker.apply(new)
        self.assertEqual(ranker.apply(old), (0, 2))
        self.assertEqual(ranker.apply(new), (1, 2))
        self.assertEqual(saved, (0, 2))

    def test_busy(self):
        count = words._counts
        ranker = WordRanking((b"cat",), 1)

        def callback(raw):
            with self.assertRaises(RuntimeError):
                ranker.apply(raw)
            with self.assertRaises(RuntimeError):
                ranker.clear()
            return count(raw)

        with patch.object(words, "_counts", callback):
            self.assertEqual(ranker.apply(b"cat"), (0,))
        self.assertEqual(ranker.apply(b""), (0,))


if __name__ == "__main__":
    unittest.main()
