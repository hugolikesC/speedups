"""The optional native writer is built only with SPEEDUPS_BUILD_FASTOBJECTS=1."""
from hashlib import sha256
from importlib import resources
import json
import os
from pathlib import Path
import sys
import sysconfig
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from speedups.fastobjects import build, load

SUPPORTED = (sys.implementation.name == "cpython" and sys.version_info >= (3, 10)
             and sys.platform in ("darwin", "linux")
             and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1"))
REQUESTED = os.environ.get("SPEEDUPS_BUILD_FASTOBJECTS") == "1"


class SourceTests(unittest.TestCase):
    def test_measured_source(self):
        data = resources.files("speedups").joinpath("objects.c").read_bytes()
        self.assertEqual(sha256(data).hexdigest(),
                         "893b0fd672b0bdf01f0da4857a3164b73bc234500ff3b2b4b82540809207ba61")

    def test_unsupported(self):
        with patch.object(sys, "platform", "unsupported"), self.assertRaises(RuntimeError):
            build("object-output")
        with patch.object(sys, "platform", "unsupported"), self.assertRaises(RuntimeError):
            load("object-output")

    @unittest.skipUnless(SUPPORTED, "needs regular CPython")
    def test_wrong_filename(self):
        with patch("subprocess.run", side_effect=AssertionError):
            for name in ("_fastobjects", "_fastobjects.so", "_fastrows.py", "object.abi3.so"):
                with self.assertRaises(ValueError):
                    load(name)


def reference(record):
    return json.dumps(record, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


@unittest.skipUnless(SUPPORTED and REQUESTED, "requires explicit native build")
class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory(prefix="object output ")
        cls.addClassCleanup(folder.cleanup)
        cls.root = Path(folder.name) / "subfolder"
        cls.lib = build(cls.root)
        cls.make = staticmethod(load(cls.lib))

    def test_build_and_load(self):
        self.assertEqual(list(self.root.resolve().iterdir()), [self.lib])
        saved = self.lib.read_bytes()
        with self.assertRaises(ValueError):
            build(self.root)
        self.assertEqual(saved, self.lib.read_bytes())
        with patch("subprocess.run", side_effect=AssertionError):
            obj = load(str(self.lib))()
            self.assertEqual(obj.encode({}), b"{}")

    def test_mutation_order_and_booleans(self):
        a, b = self.make(), self.make()
        data = {"active": True, "id": 1, "group": "🌊\tΩ"}
        saved = a.encode(data)
        self.assertEqual(saved, reference(data))
        data["active"] = 1
        self.assertNotEqual(a.encode(data), saved)
        data["active"] = data.pop("active")
        data["id"] = False
        self.assertEqual(a.encode(data), reference(data))
        self.assertEqual(b.encode(data), reference(data))
        data.clear()
        self.assertEqual(a.encode(data), b"{}")
        self.assertIsNone(a.clear())
        self.assertIs(type(saved), bytes)
        self.assertEqual(saved, '{"active":true,"id":1,"group":"🌊\tΩ"}'.replace("\t", "\\t").encode())

    def test_limits_and_recovery(self):
        class Subclass(str):
            pass

        obj = self.make()
        name = 'Ω"\x00' * 2000
        good = {name: "水\\\n🐟" * 500, "": None, "min": -(1 << 63), "max": (1 << 63) - 1}
        want = reference(good)
        for bad in ([], {0: "x"}, {Subclass("x"): 1}, {"ok": 1, "v": 3.4}, {"k": [1]},
                    {"k": Subclass("z")}, {"nested": {}}):
            with self.assertRaises(TypeError):
                obj.encode(bad)
            self.assertEqual(obj.encode(good), want)
        for bad in ({name: -(1 << 63) - 1}, {name: 1 << 63}, {name: "\ud800"},
                    {"\udfff": 3}, {"text": "abc" * 2000 + "\ud800"}):
            with self.assertRaises(ValueError):
                obj.encode(bad)
            self.assertEqual(obj.encode(good), want)


if __name__ == "__main__":
    unittest.main()
