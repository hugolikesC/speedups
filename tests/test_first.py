"""Results and work of the no-training batch adapter."""
import random
from pathlib import Path
import subprocess
import sys
import unittest

from speedups.first import map_once


class FirstMapTests(unittest.TestCase):
    def test_direct_and_empty(self):
        self.assertEqual(map_once(abs, ()), ())
        self.assertEqual(map_once(abs, (-1, 2, -3)), (1, 2, 3))
        with self.assertRaises(TypeError):
            map_once(abs, [1])
        with self.assertRaises(TypeError):
            map_once(12, ())

    def test_exact_reuse_and_no_state_between_calls(self):
        calls = []

        def normalize(item):
            calls.append(item)
            return item.casefold() if item else None

        items = ("Straße", "Left", "", "Left") * 4000
        expected = ("strasse", "left", None, "left") * 4000
        for i in (1, 2):
            self.assertEqual(map_once(normalize, items), expected)
            self.assertEqual(calls, ["Straße", "Left", ""] * i)

    def test_all_unique(self):
        seen = []
        items = tuple(range(10000))
        self.assertEqual(map_once(seen.append, items), (None,) * len(items))
        self.assertEqual(seen, list(items))

    def test_unfamiliar_values_use_direct_semantics(self):
        class Key(int):
            def __hash__(self):
                raise AssertionError("no implicit comparisons for user types")

        for values in ((1, True, Key(1), 1.0), ("a", b"a"), (b"a", "a"),
                       ([], [1]), (0.0, -0.0), (1, False, 0)):
            items = values[:1] * 6000 + values
            show = lambda x: (type(x).__name__, repr(x))
            self.assertEqual(map_once(show, items), tuple(map(show, items)))

    def test_changed_distribution_and_large_values(self):
        huge = 1 << 200
        items = (huge, -huge, 0) * 1500 + tuple(range(10000)) + (0, 2) * 6000
        self.assertEqual(map_once(abs, items), tuple(map(abs, items)))
        self.assertEqual(map_once(lambda v: None, items), (None,) * len(items))

    def test_no_truncation_or_ignored_errors(self):
        for exc in (LookupError, KeyError, ValueError, StopIteration):
            def fail(x):
                if x == 8:
                    raise exc("failure")
                return x

            for row in ((8,), tuple(range(65)), (2,) * 100 + (8,), (2,) * 8200 + (8,)):
                with self.assertRaises(RuntimeError if exc is StopIteration else exc):
                    map_once(fail, row)
                self.assertEqual(map_once(abs, row), row)

    def test_differential_boundaries(self):
        rng = random.Random(91873)
        for n in (1, 31, 32, 33, 255, 4095, 4096, 4097, 8192, 8193):
            for size in (1, 9, 250, n):
                values = tuple(rng.randrange(size) for _ in range(n))
                for items in (values, tuple(map(str, values)),
                              tuple(str(x).encode() for x in values)):
                    f = lambda v: (v, repr(v))
                    self.assertEqual(map_once(f, items), tuple(map(f, items)))

    def test_light_import(self):
        # The wheel can be installed or on sys.path as a zip archive.
        import speedups
        folder = str(Path(speedups.__file__).parent.parent)
        result = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", """
import sys
sys.path.insert(0, sys.argv[1])
before = set(sys.modules)
from speedups.first import map_once
print(sorted(name for name in set(sys.modules)-before if name.startswith('speedups')))
print(map_once(abs, (-5,)))
""", folder], text=True, stdout=subprocess.PIPE, check=True)
        self.assertEqual(result.stdout.splitlines(), ["['speedups', 'speedups.first']", "(5,)"])


if __name__ == "__main__":
    unittest.main()
