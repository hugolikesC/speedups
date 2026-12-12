"""Small end-to-end checks for the CSV adapter and benchmark fixtures."""
from contextlib import redirect_stdout
from fractions import Fraction
from io import BytesIO, StringIO, TextIOWrapper
import json
from pathlib import Path
from random import Random
import unittest
from unittest.mock import patch

import bench
from bitplanes import PackedScores
from incremental import IncrementalScores
import score


EXAMPLE = str(Path(__file__).with_name("example.csv"))


def invoke(*args, text=""):
    out = StringIO()
    with patch("sys.stdin", StringIO(text)), redirect_stdout(out):
        score.main(list(args))
    return json.loads(out.getvalue())


class CommandTests(unittest.TestCase):
    def test_fixture(self):
        pairs = invoke("pairs", EXAMPLE, "family", "reviewed")
        self.assertEqual(pairs, {"rows": 6, "accuracy": "1/2", "macro_f1": "47/90"})
        ranked = invoke("ranks", EXAMPLE, "priority", "positive", "--bins", "6",
                        "--top", "3", "--at", "5")
        self.assertEqual((ranked["threshold"], ranked["auc"]), (1, "3/8"))
        self.assertEqual(ranked["top"], {"threshold": 4, "positive": 2, "negative": 1})
        self.assertEqual(ranked["at"], {"threshold": 5, "positive": 1, "negative": 1})
        for batch in ("1", "2", "4", "12"):
            grouped = invoke("packed", EXAMPLE, "family", "reviewed", "source",
                             "--group", "north", "--batch", batch)
            all_rows = invoke("packed", EXAMPLE, "family", "reviewed", "source", "--batch", batch)
            self.assertEqual(grouped["counts"], all_rows["counts"])
            self.assertEqual(grouped["counts"], {"reviewed": [3, 6], "source": [5, 6]})
            self.assertEqual(grouped["groups"]["north"], {"reviewed": [3, 4], "source": [3, 4]})
            result = invoke("text", EXAMPLE, "item", "key", "alias", "--batch", batch)
            self.assertEqual(result, {"rows": 6, "exact_match": "2/3", "f1": "53/60"})

    def test_replacements(self):
        result = invoke("pairs", EXAMPLE, "family", "reviewed", "--replace", "-",
                        text="row_id,family,reviewed\n1,blue,blue\n3,red,red\n5,green,green\n")
        self.assertEqual(result["replacements"], 3)
        self.assertEqual(result["after"], {"rows": 6, "accuracy": "1", "macro_f1": "1"})

    def test_quoted_input(self):
        self.assertEqual(
            invoke("text", "-", "value", "ref", text='value,ref\n"One,\n two","one, TWO"\n'),
            {"rows": 1, "exact_match": "1", "f1": "1"})

    def test_binary_stdin(self):
        for data, valid in ((b"\xef\xbb\xbfa,b\rX,X\r", True), (b"a,b\nX,\xff\n", False)):
            with TextIOWrapper(BytesIO(data), encoding="latin-1") as stream:
                with patch("sys.stdin", stream), redirect_stdout(StringIO()) as output:
                    if valid:
                        score.main(["pairs", "-", "a", "b"])
                        self.assertEqual(json.loads(output.getvalue())["accuracy"], "1")
                    else:
                        with self.assertRaises(SystemExit):
                            score.main(["pairs", "-", "a", "b"])
                    self.assertFalse(stream.buffer.closed)

    def test_large_exact_json_fraction(self):
        value = Fraction(-1, 10**5017 + 1)
        result = json.loads(json.dumps(value, default=score._fraction))
        self.assertEqual(result, "-1/1" + "0" * 5016 + "1")
        self.assertEqual(score._fraction(Fraction(1)), "1")

    def test_rejections(self):
        for table in ("a,b,b\n1,2,3\n", "a,b\n1\n", "a,b\n1,2,3\n",
                      "id,b\n0,1\n", 'a,b\n"1,2\n'):
            with self.assertRaises(SystemExit):
                invoke("pairs", "-", "a", "b", text=table)
        with self.assertRaisesRegex(SystemExit, "0 or 1"):
            invoke("packed", "-", "a", "b", "--group", "g", text="a,b,g\none,one,3\n")
        with self.assertRaisesRegex(SystemExit, "outside"):
            invoke("ranks", "-", "s", "p", "--bins", "2", text="s,p\n2,1\n")
        with self.assertRaisesRegex(SystemExit, "row_id"):
            invoke("pairs", EXAMPLE, "family", "reviewed", "--replace", "-",
                   text="row_id,family,reviewed\n100,red,red\n")
        with self.assertRaisesRegex(SystemExit, "zero"):
            invoke("text", "-", "v", "k", text="k,v\n")

    def test_aligned_agreement(self):
        rng = Random(86547)
        for n in (1, 7, 53, 1227):
            data = [[rng.randrange(6) for _ in range(n)] for _ in range(4)]
            x, rest = data[0], data[1:]
            packed = PackedScores(x, dict(enumerate(rest)), choices=6)
            for i, y in enumerate(rest):
                pairs = IncrementalScores.from_columns(x, y)
                self.assertEqual(pairs.scores()[0], Fraction(*packed.counts()[i]))

    def test_benchmark_equivalence(self):
        for n, bins in ((1, 1), (11, 3), (123, 64)):
            settings = bench.arguments(["--rows", str(n), "--bins", str(bins),
                                        "--groups", "3", "--edits", "9"])
            for case in bench.cases(settings):
                with self.subTest(case=case.name, rows=n):
                    self.assertEqual(case.observe(case.reference()()), case.observe(case.candidate()()))


if __name__ == "__main__":
    unittest.main()
