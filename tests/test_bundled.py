"""The portable wheel stays portable and the bundled path is explicit."""
import sys
import types
import unittest
from unittest.mock import patch

import speedups
from speedups.accelerator import Accelerator
from speedups.first import map_bundled, map_once, map_stages, map_stages_bundled


class BundledTests(unittest.TestCase):
    def test_extension_absent(self):
        with patch.dict(sys.modules, {"speedups._fused": None}):
            self.assertEqual(map_once(abs, (-1,)), (1,))
            self.assertEqual(map_stages(abs, str, (-1,)), ("1",))
            with self.assertRaisesRegex(ImportError, "native speedups-lab wheel"):
                map_stages_bundled(abs, str, ())
            self.assertEqual(Accelerator().map(abs)((-1,)), (1,))
            with self.assertRaisesRegex(ImportError, "native speedups-lab wheel"):
                Accelerator.from_bundled()
            with self.assertRaisesRegex(ImportError, "native speedups-lab wheel"):
                map_bundled(abs, ())
            with self.assertRaises(TypeError):
                Accelerator.from_bundled(capacity=True)

    def test_explicit_calls(self):
        module = types.ModuleType("speedups._fused")
        calls = []

        def apply(function, items):
            calls.append("map")
            return tuple(map(function, items))

        def first(score, post, k, job):
            calls.append(("first", k, job))
            return ((0,),)

        def stages(prepare, finish, items):
            calls.append("stages")
            return tuple(map(finish, map(prepare, items)))

        module.map_stages = stages
        module.map_once = apply
        module.first = first
        with patch.dict(sys.modules, {"speedups._fused": module}), \
                patch.object(speedups, "_fused", module, create=True):
            engine = Accelerator.from_bundled(verify=True)
            self.assertEqual(calls, [])
            self.assertEqual(map_bundled(items=(-7, -9), function=abs), (7, 9))
            self.assertEqual(map_stages_bundled(items=(-5, 5), finish=str, prepare=abs), ("5", "5"))
            job = ((), (((), (-7, 5)),))
            self.assertEqual(engine.first_integers(abs, int, job, k=1), ((0,),))
            self.assertEqual(engine.bounds(b"ab", b"ac"), Accelerator().bounds(b"ab", b"ac"))
            self.assertEqual(engine.map(abs)((-2, 2)), (2, 2))
            self.assertEqual(calls, ["map", "stages", ("first", 1, job)])

            def fail(item):
                raise ModuleNotFoundError("application dependency", name="other")

            with self.assertRaisesRegex(ModuleNotFoundError, "application dependency"):
                map_bundled(fail, (2,))
            with self.assertRaisesRegex(ModuleNotFoundError, "application dependency"):
                map_stages_bundled(abs, fail, (2,))
            with self.assertRaisesRegex(ModuleNotFoundError, "application dependency"):
                map_stages_bundled(fail, abs, (2,))

    def test_incomplete_install_raises(self):
        module = types.ModuleType("speedups._fused")
        with patch.dict(sys.modules, {"speedups._fused": module}):
            with self.assertRaises(ImportError):
                map_bundled(abs, ())
            with self.assertRaises(ImportError):
                map_stages_bundled(abs, str, ())
            with self.assertRaises(ImportError):
                Accelerator.from_bundled()


if __name__ == "__main__":
    unittest.main()
