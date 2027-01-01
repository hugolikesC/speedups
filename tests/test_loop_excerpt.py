"""The optional source excerpt must not change the function that gets accelerated."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from speedups import _loop_plan as plan
from speedups._loop_excerpt import extract
from speedups.accelerator import Accelerator
from speedups.loops import accelerate, loop_method


SOURCE = b"def price(n):\n    return sum(i*2+1 for i in range(n))\n"
FILL = b"def unrelated(q):\n    return q+2\n\n" * 150


class ExcerptTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "prices.py"

    def module(self, source):
        self.path.write_bytes(source)
        return runpy.run_path(str(self.path))

    def lengths(self, function, n=600):
        sizes = []
        parse = plan._parse

        def record(data, path, mode):
            if mode == "exec":
                sizes.append(len(data))
            return parse(data, path, mode)

        with patch.object(plan, "_parse", record):
            self.assertEqual(loop_method(function, n), "rounded")
        return sizes

    def test_start_middle_end_and_newlines(self):
        for beginning, end in ((b"", FILL), (FILL, FILL), (FILL, b"")):
            for sep in (b"\n", b"\r\n", b"\r"):
                data = (beginning + SOURCE + end).replace(b"\n", sep)
                f = self.module(data)["price"]
                self.assertEqual(self.lengths(f), [len(SOURCE)])
                self.assertEqual(accelerate(f)(10**15), 10**30)
                self.assertEqual(Accelerator(verify=True).run_loop(f, 1037), f(1037))

    def test_two_definitions_with_same_name(self):
        data = FILL + SOURCE + b"first = price\n" + SOURCE.replace(b"+1", b"+2")
        mod = self.module(data)
        for name, result in (("first", 600**2), ("price", 600*601)):
            f = mod[name]
            self.assertEqual(self.lengths(f), [len(SOURCE)])
            self.assertEqual(accelerate(f)(600), result)

    def test_small_and_ambiguous_files_use_the_whole_parser(self):
        for head in (b"", b"# coding: utf-8\n" + FILL, b"\xef\xbb\xbf" + FILL,
                     b"'''a string'''\n" + FILL, b"p = 0 + \\\n2\n" + FILL):
            f = self.module(head + SOURCE)["price"]
            self.assertEqual(self.lengths(f), [len(head + SOURCE)])
            self.assertEqual(accelerate(f)(513), 513**2)

    def test_invalid_or_ambiguous_suggestions_do_not_disable_full_read(self):
        f = self.module(FILL + SOURCE)["price"]
        for piece in (None, b"def price(n):", b"def other(n): return 0", SOURCE + SOURCE):
            with patch("speedups._loop_excerpt.extract", return_value=piece):
                self.assertEqual(self.lengths(f)[-1], len(FILL + SOURCE))
                self.assertEqual(accelerate(f)(600), 360000)

    def test_multiline_body_includes_unindented_lines(self):
        source = (b"def price(\nn,\n):\n    \"\"\"A note.\nNo indentation.\n\"\"\"\n"
                  b"    return sum(\ni*2+1\nfor i in range(n)\n)\n")
        f = self.module(FILL + source + FILL)["price"]
        self.assertEqual(self.lengths(f), [len(source)])
        self.assertEqual(accelerate(f)(701), 701**2)

    def test_stale_nested_code_and_literal_types(self):
        f = self.module(FILL + SOURCE)["price"]
        for new in (b"+2", b"+True", b"+1.0"):
            self.path.write_bytes(FILL + SOURCE.replace(b"+1", new))
            self.assertEqual(loop_method(f, 701), "original")
            self.assertIs(accelerate(f), f)
            self.assertEqual(f(701), 701**2)

    def test_defaults_use_live_values_without_executing_the_header(self):
        source = (b"seen=[]\ndef tick():\n    seen.append(1)\n    return 700\n"
                  b"def price(n=tick()):\n    return sum(i*2+1 for i in range(n))\n")
        mod = self.module(FILL + source)
        fn = mod["price"]
        fast = accelerate(fn)
        self.assertEqual(fast(), 700**2)
        fn.__defaults__ = (810,)
        self.assertEqual(fast(), 810**2)
        self.assertEqual(mod["seen"], [1])
        self.assertEqual(loop_method(fast), "rounded")

    def test_changed_builtin_or_function_after_wrapping(self):
        f = self.module(FILL + SOURCE)["price"]
        fast = accelerate(f)
        self.assertEqual(loop_method(fast, 600), "rounded")
        f.__globals__["sum"] = lambda values: 73
        self.assertEqual(loop_method(fast, 600), "original")
        self.assertEqual(fast(600), 73)
        del f.__globals__["sum"]
        f.__code__ = (lambda n: -n).__code__
        self.assertEqual(loop_method(fast, 600), "original")
        self.assertEqual(fast(600), -600)

    def test_whole_file_limit_still_applies(self):
        f = self.module(SOURCE + b"#" * (512 << 10))["price"]
        self.assertIs(accelerate(f), f)

    def test_no_substitute_for_wrong_line_or_unclosed_string(self):
        self.assertIsNone(extract(SOURCE, 2, "price", 2))
        self.assertIsNone(extract(b'"""\n' + SOURCE + b'"""\n', 2, "price", 3))
        self.assertIsNone(extract(SOURCE, 1, "other", 2))
        self.assertIsNone(extract(SOURCE, 1, "price", 99))
        self.assertIsNone(extract(SOURCE, 1, "price", 0))


if __name__ == "__main__":
    unittest.main()
