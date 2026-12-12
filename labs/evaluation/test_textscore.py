"""Check the compiled text comparator against simple multiset definitions."""

from collections import Counter, UserString
from decimal import Inexact, ROUND_UP, localcontext
from fractions import Fraction
from itertools import product
from random import Random
import unicodedata
import unittest

if __package__:
    from .textscore import TextScorer, normalize, score_answer
else:
    from textscore import TextScorer, normalize, score_answer


def reference_tokens(text):
    canonical = unicodedata.normalize("NFC", text)
    return unicodedata.normalize("NFC", canonical.casefold()).split()


def brute(value, alternatives):
    if isinstance(alternatives, str):
        alternatives = [alternatives]
    left = reference_tokens(value)
    exact, best = Fraction(0), Fraction(0)
    for raw in alternatives:
        right = reference_tokens(raw)
        common = sum((Counter(left) & Counter(right)).values())
        total = len(left) + len(right)
        f1 = Fraction(2 * common, total) if total else Fraction(1)
        exact = max(exact, Fraction(int(left == right)))
        best = max(best, f1)
    return exact, best


class ProductCode(str):
    """Inventory codes compare and display without their hyphens."""

    def __str__(self):
        return self.replace("-", "")

    def __hash__(self):
        return hash(str(self))

    def __eq__(self, other):
        return isinstance(other, ProductCode) and str(self) == str(other)

    def __ne__(self, other):
        return not self == other


class TextScoreTests(unittest.TestCase):
    def test_nonstring_cannot_reuse_a_cached_string(self):
        bad = UserString("A-B")
        with self.assertRaises(TypeError):
            score_answer(bad, "A-B")
        with self.assertRaises(TypeError):
            score_answer("A-B", [bad])
        for capacity in (0, 1, 2):
            # Two keys exercise uncached, shared LRU and per-key FIFO paths.
            scorer = TextScorer(["A-B", "other"], cache_size=capacity)
            scorer.score(0, "A-B")
            with self.assertRaises(TypeError):
                scorer.score(0, bad)
            for rows in ([bad, "other"], (bad, "other"), iter([bad, "other"])):
                scorer.score(0, "A-B")
                with self.assertRaises(TypeError):
                    scorer.score_many(rows)
            with self.assertRaises(TypeError):
                TextScorer([["A-B"], [bad]], cache_size=capacity)
            self.assertEqual(scorer.mean(["A-B", "other"]), (1, 1))

    def test_subclass_equality_does_not_hide_punctuation(self):
        a, b = ProductCode("A-B"), ProductCode("AB")
        self.assertEqual(a, b)
        self.assertEqual(normalize(a), "a-b")
        self.assertEqual(score_answer(a, b), (0, 0))
        for capacity in (0, 1, 2):
            # Both raw strings and tuples of references can be cache keys.
            for keys in ([a, b], [[a, "other"], [b, "other"]]):
                scorer = TextScorer(keys, cache_size=capacity)
                self.assertEqual(scorer.score(0, a), (1, 1))
                self.assertEqual(scorer.score(0, b), (0, 0))
                self.assertEqual(scorer.score_many([a, b]), [(1, 1), (1, 1)])
                self.assertEqual(scorer.score_many((b, a)), [(0, 0), (0, 0)])
                self.assertEqual(list(scorer.iter_scores(iter([b, b]))), [(0, 0), (1, 1)])

    def test_normalization(self):
        labels = [
            ("  The\tA  an  ", "the a an"),
            ("\n\t\u00a0", ""),
            ("C++ C#  $5.00  X-ray A/B", "c++ c# $5.00 x-ray a/b"),
            ("Straße\u00a0CAFE\u0301  ", "strasse café"),
            ("A\u030a  Å  Σ ς σ", "å å σ σ σ"),
            ("one—two\u200bthree", "one—two\u200bthree"),
            ("\u01f0", "\u01f0"),
            ("İ I ı i", "i\u0307 i ı i"),
            ("K ﬂower Ａ", "k flower ａ"),
            ("東京\u3000雪  👩\u200d🔬", "東京 雪 👩\u200d🔬"),
        ]
        for original, expected in labels:
            self.assertEqual(normalize(original), expected)
            self.assertEqual(normalize(expected), expected)
        self.assertEqual(score_answer("ß", "SS"), (1, 1))
        self.assertEqual(score_answer("C++", "C"), (0, 0))
        self.assertEqual(score_answer("café", "cafe"), (0, 0))
        self.assertEqual(score_answer("Blue-sky", "blue sky"), (0, 0))

    def test_order_counts_and_empty(self):
        cases = [
            ("", " \n ", (1, 1)),
            ("", "oak", (0, 0)),
            ("oak", "", (0, 0)),
            (" ", ["maple", ""], (1, 1)),
            ("elm oak", "oak oak elm", (0, Fraction(4, 5))),
            ("a b b", "b a a", (0, Fraction(2, 3))),
            ("red blue", "blue red", (0, 1)),
            ("blue red", ["red blue", "blue red"], (1, 1)),
            ("oak birch", ["oak birch one two three four", "oak"], (0, Fraction(2, 3))),
        ]
        scorer = TextScorer([refs for _, refs, _ in cases])
        for i, (text, refs, expected) in enumerate(cases):
            self.assertEqual(score_answer(text, refs), expected)
            self.assertEqual(scorer.score(i, text), expected)
            self.assertTrue(all(isinstance(x, Fraction) for x in scorer.score(i, text)))

    def test_exhaustive_short_records(self):
        words = [" ".join(t) for n in range(5) for t in product(("a", "b"), repeat=n)]
        scorer = TextScorer(words)
        for value in words:
            expected = [brute(value, w) for w in words]
            self.assertEqual(scorer.score_many([value] * len(words)), expected)

    def test_indexed_references(self):
        refs = [f"part-{i} bin-{i % 4} north north" for i in range(41)]
        refs.extend(["", "south east", "east south", "north east north north"])
        texts = ["", "unrelated", "part-3", "north", "north east", "south east",
                 "bin-1 NORTH PART-29 north", "north north north south", refs[27]]
        for choices in (refs, refs[::-1], refs + refs, refs[:11], refs[:12]):
            scorer = TextScorer([choices] * len(texts))
            expected = [brute(text, choices) for text in texts]
            self.assertEqual(scorer.score_many(texts), expected)
            self.assertEqual([score_answer(t, iter(choices)) for t in texts], expected)

    def test_randomized_multisets(self):
        rng = Random(715)
        terms = ["oak", "Elm", "ELM", "red", "red", "STRASSE", "Straße",
                 "a", "A/B", "c++", "x_y", "x-y", "café", "CAFE\u0301", "7.1", "♣"]

        def title():
            return rng.choice([" ", "\t", "  ", "\u2003"]).join(
                rng.choices(terms, k=rng.randrange(9)))

        pool = [title() for _ in range(96)]
        keys = [rng.choices(pool, k=rng.choice((1, 3, 9, 15, 28))) for _ in range(170)]
        values = [rng.choice(pool) if i % 4 else title() for i in range(len(keys))]
        expected = [brute(t, k) for t, k in zip(values, keys)]
        means = tuple(sum(column, Fraction(0)) / len(keys) for column in zip(*expected))
        for capacity in (0, 1, 7, 4096):
            scorer = TextScorer((iter(k) for k in keys), cache_size=capacity)
            self.assertEqual(scorer.score_many(iter(values)), expected)
            self.assertEqual(list(scorer.iter_scores(values)), expected)
            self.assertEqual(scorer.mean(values), means)

    def test_precompilation_and_cache_bounds(self):
        key = ["RED", "blue"]
        scorer = TextScorer([key, ["blue", "Red", "red"], "yellow"], cache_size=1)
        key[:] = ["yellow"]
        self.assertEqual(len(scorer), 3)
        self.assertEqual(scorer.score_many(["blue"] * 3), [(1, 1), (1, 1), (0, 0)])
        info = scorer.cache_info()
        self.assertEqual(info["pairs"].hits, 1)
        self.assertEqual(info["strings"].hits, 1)
        for i in range(75):
            scorer.score(0, str(i))
        for cache in scorer.cache_info().values():
            self.assertEqual(cache.maxsize, 1)
            self.assertEqual(cache.currsize, 1)
        scorer.clear_cache()
        for cache in scorer.cache_info().values():
            self.assertEqual((cache.hits, cache.misses, cache.currsize), (0, 0, 0))
        self.assertEqual(scorer.score(0, "red"), (1, 1))
        other = TextScorer(["x", "x"], cache_size=0)
        other.score_many(["x", "x"])
        for cache in other.cache_info().values():
            self.assertEqual((cache.currsize, cache.hits), (0, 0))

    def test_shared_fifo_eviction(self):
        scorer = TextScorer([["oak", "red"], "elm", ["RED", "oak"]], cache_size=2)
        results = [scorer.score(i, text) for i, text in
                   [(0, "red"), (1, "red"), (2, "red"), (0, "blue"), (1, "red"), (2, "red")]]
        self.assertEqual(results, [(1, 1), (0, 0), (1, 1), (0, 0), (0, 0), (1, 1)])
        info = scorer.cache_info()["pairs"]
        self.assertEqual((info.hits, info.misses, info.currsize), (2, 4, 2))
        scorer.clear_cache()
        self.assertEqual(scorer.cache_info()["pairs"].currsize, 0)
        self.assertEqual(scorer.score_many(("red", "elm", "red")), [(1, 1)] * 3)
        self.assertEqual(scorer.cache_info()["pairs"].hits, 1)
        with self.assertRaises(TypeError):
            scorer.score_many(["red", None, "elm"])
        info = scorer.cache_info()["pairs"]
        self.assertEqual(info.hits + info.misses, 4)
        self.assertEqual(scorer.score_many(["elm", "elm", "elm"]), [(0, 0), (1, 1), (0, 0)])

    def test_repeated_catalog_with_churn(self):
        catalog = [["café", "blue mug"], ["C++", "a/b"], ["elm oak", "maple"], [""]]
        keys = [catalog[i % len(catalog)] for i in range(300)]
        scorer = TextScorer(keys, cache_size=5)
        for step in range(4):
            values = [("CAFE\u0301", "c++", "oak elm", " ", str(i + step))[i % 5]
                      for i in range(len(keys))]
            expected = [brute(text, refs) for text, refs in zip(values, keys)]
            self.assertEqual(scorer.score_many(values), expected)
            self.assertEqual(scorer.score_many(tuple(values)), expected)
            self.assertEqual(list(scorer.iter_scores(iter(values))), expected)
            for cache in scorer.cache_info().values():
                self.assertLessEqual(cache.currsize, 5)

    def test_half_even_and_exact_means(self):
        scorer = TextScorer(["north"] * 8)
        for hits, expected in ((1, "0.12"), (3, "0.38"), (5, "0.62"), (7, "0.88")):
            texts = ["north"] * hits + ["south"] * (8 - hits)
            self.assertEqual(scorer.evaluate(texts, places=2),
                             {"exact_match": expected, "f1": expected})
        self.assertEqual(scorer.evaluate(["north"] * 4 + ["south"] * 4, places=0),
                         {"exact_match": "0", "f1": "0"})
        scorer = TextScorer(["oak a b c d", "elm"])
        self.assertEqual(scorer.mean(["oak", "pine"]), (0, Fraction(1, 6)))
        self.assertEqual(scorer.evaluate(["oak", "pine"], places=2),
                         {"exact_match": "0.00", "f1": "0.17"})
        carry = TextScorer(["x"] * 200)
        self.assertEqual(carry.evaluate(["x"] * 199 + [""], places=2)["f1"], "1.00")

    def test_decimal_context_does_not_change_output(self):
        scorer = TextScorer(["oak elm"])
        with localcontext() as context:
            context.prec = 1
            context.rounding = ROUND_UP
            context.traps[Inexact] = True
            self.assertEqual(scorer.evaluate(["oak"]), {"exact_match": "0.000000", "f1": "0.666667"})
            self.assertEqual(scorer.evaluate(["oak"], places=5000)["f1"], "0." + "6" * 4999 + "7")

    def test_row_count_and_types(self):
        empty = TextScorer([])
        self.assertEqual(empty.score_many([]), [])
        with self.assertRaises(ValueError):
            empty.evaluate([])
        for bad in ("title", b"title", [None], [["ok", 3]]):
            with self.assertRaises(TypeError):
                TextScorer(bad)
        with self.assertRaises(ValueError):
            TextScorer([[]])
        with self.assertRaises(ValueError):
            score_answer("", ())
        with self.assertRaises(TypeError):
            normalize(None)
        scorer = TextScorer(["a", "b"])
        for answers in ([], ["a"], ["a", "b", "c"]):
            for call in (scorer.score_many, scorer.mean, scorer.evaluate):
                for records in (answers, tuple(answers), iter(answers)):
                    with self.assertRaises(ValueError):
                        call(records)
        for bad in ("ab", ["a", 7], [b"a", "b"]):
            with self.assertRaises(TypeError):
                scorer.score_many(bad)
        for bad_index in (-1, 2):
            with self.assertRaises(IndexError):
                scorer.score(bad_index, "a")
        for bad in (None, True, 3.0):
            with self.assertRaises(TypeError):
                TextScorer([], cache_size=bad)
            with self.assertRaises(TypeError):
                scorer.evaluate(["", ""], places=bad)
            with self.assertRaises(TypeError):
                scorer.score(bad, "a")
        with self.assertRaises(ValueError):
            TextScorer([], cache_size=-1)
        with self.assertRaises(ValueError):
            scorer.evaluate(["", ""], places=-1)


if __name__ == "__main__":
    unittest.main()
