"""Synthetic checks. Run this script beside store.py with Python 3.10+."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import store


NS = "3c" * 32
OTHER = "91" * 32
SHORT = "f0" * 20
LONG = "9b" * 32


def signed(payload, version=1):
    prefix = f"speedups-history-v{version} {NS} ".encode("ascii")
    return prefix + sha256(prefix + payload).hexdigest().encode("ascii") + b"\n" + payload


class Snapshot(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.directory = self.root / "nested" / "cache"
        self.file = self.directory / store.FILENAME

    def test_generations(self):
        directory = self.directory
        self.assertEqual(store.load(directory, NS), {})
        self.assertFalse(directory.exists())
        values = {SHORT: ["syntax", None, ["🔬\n\0\\", -2**103, None], []],
                  LONG: 0, "a" * 40: "\ud800\udc00\udcff"}
        self.assertIsNone(store.save(directory, NS, values))
        current = store.load(directory, NS)
        self.assertEqual(current, values)
        values[SHORT].clear()
        self.assertEqual(current[SHORT][1], None)
        current[SHORT][2].clear()
        self.assertEqual(store.load(directory, NS)[SHORT][2][1], -2**103)
        self.assertEqual(store.load(directory, OTHER), {})
        store.save(directory, NS, {LONG: ""})
        self.assertEqual(store.load(directory, NS), {LONG: ""})
        store.save(directory, OTHER, {SHORT: 123})
        self.assertEqual(store.load(directory, NS), {})
        self.assertEqual(store.load(directory, OTHER), {SHORT: 123})
        store.save(directory, OTHER, {})
        self.assertEqual(store.load(directory, OTHER), {})
        self.assertEqual(list(directory.iterdir()), [self.file])

    def test_contract(self):
        class Text(str):
            pass

        class Number(int):
            pass

        class Array(list):
            pass

        class Mapping(dict):
            pass

        directory = self.directory
        for tag in (None, 0, NS.upper(), NS + "\n", NS[:-1], "３" * 64, Text(NS)):
            with self.assertRaises(ValueError):
                store.load(directory, tag)
            with self.assertRaises(ValueError):
                store.save(directory, tag, {})
        self.assertFalse(directory.exists())
        cyclic = []
        cyclic.append(cyclic)
        bad = [None, [1], Mapping(), {SHORT: None}, {SHORT: cyclic}]
        for oid in (None, 0, "", SHORT[:-1], SHORT + "0", SHORT.upper(),
                    LONG[:-1], LONG + "0", SHORT + "\n", Text(SHORT), "Ａ" * 40):
            bad.append({oid: 0})
        for result in (True, False, 2.0, float("nan"), object(), {}, (), b"abc",
                       Text("text"), Array(), Number(0)):
            bad.extend(({LONG: result}, {LONG: [[result]]}))
        store.save(directory, NS, {SHORT: "old"})
        for values in bad:
            with self.assertRaises(ValueError):
                store.save(directory, OTHER, values)
        self.assertEqual(store.load(directory, NS), {SHORT: "old"})
        self.assertEqual(list(directory.iterdir()), [self.file])

    def test_integrity(self):
        store.save(self.directory, NS, {SHORT: [1, "a", None]})
        raw = self.file.read_bytes()
        self.assertEqual(raw, signed(b'{"' + SHORT.encode() + b'":[1,"a",null]}'))
        for i in range(len(raw)):
            for altered in (raw[:i], raw[:i] + bytes([raw[i] ^ 1]) + raw[i + 1:]):
                with self.subTest(position=i, size=len(altered)):
                    self.file.write_bytes(altered)
                    with self.assertRaises(ValueError):
                        store.load(self.directory, NS)
        for altered in (raw + b" ", raw + b"\n", raw.replace(NS.encode(), OTHER.encode())):
            self.file.write_bytes(altered)
            with self.assertRaises(ValueError):
                store.load(self.directory, OTHER)
        store.save(self.directory, NS, {SHORT: "repaired"})
        self.assertEqual(store.load(self.directory, NS), {SHORT: "repaired"})

    def test_bad_payload_with_matching_checksum(self):
        self.directory.mkdir(parents=True)
        payloads = [b"\xff", b"{", b"[]", b'{"invalid":2}',
                    ('{"%s":0,"%s":1}' % (SHORT, SHORT)).encode()]
        for value in (None, True, {"a": 1}, [1.5], float("inf")):
            payloads.append(json.dumps({SHORT: value}).encode())
        for payload in payloads:
            self.file.write_bytes(signed(payload))
            with self.assertRaises(ValueError):
                store.load(self.directory, NS)

    def test_conflicts(self):
        self.directory.mkdir(parents=True)
        other = self.directory / "unrelated"
        other.write_bytes(b"leave me alone")

        def refused():
            with self.assertRaises(ValueError):
                store.load(self.directory, NS)
            with self.assertRaises(ValueError):
                store.save(self.directory, NS, {})

        for raw in (b"unrelated", b"", signed(b"{}", version=2)):
            self.file.write_bytes(raw)
            refused()
            self.assertEqual(self.file.read_bytes(), raw)
        self.file.unlink()
        self.file.mkdir()
        refused()
        self.assertTrue(self.file.is_dir())
        self.file.rmdir()
        store.save(self.directory, NS, {})
        self.assertEqual(other.read_bytes(), b"leave me alone")
        with self.assertRaises(OSError):
            store.save(other, NS, {})
        self.assertEqual(other.read_bytes(), b"leave me alone")

    def test_link(self):
        self.directory.mkdir(parents=True)
        target = self.root / "untouched"
        target.write_bytes(signed(b"{}"))
        try:
            self.file.symlink_to(target)
        except (NotImplementedError, OSError):
            self.skipTest("symlinks unavailable")
        for _ in range(2):
            with self.assertRaises(ValueError):
                store.load(self.directory, NS)
            with self.assertRaises(ValueError):
                store.save(self.directory, NS, {SHORT: "new"})
            self.assertTrue(self.file.is_symlink())
            if target.exists():
                self.assertEqual(target.read_bytes(), signed(b"{}"))
                target.unlink()

    def test_failed_replace(self):
        store.save(self.directory, NS, {SHORT: "old"})
        before = self.file.read_bytes()

        def fail(src, dst):
            self.assertEqual(Path(dst), self.file)
            self.assertEqual(Path(src).parent.resolve(), self.directory.resolve())
            self.assertEqual(Path(src).read_bytes(), signed(b"{}"))
            self.assertEqual(store.load(self.directory, NS), {SHORT: "old"})
            raise OSError("simulated failure")

        with patch.object(store.os, "replace", side_effect=fail) as replace:
            with self.assertRaisesRegex(OSError, "simulated failure"):
                store.save(self.directory, NS, {})
        replace.assert_called_once()
        self.assertEqual(self.file.read_bytes(), before)
        self.assertEqual(list(self.directory.iterdir()), [self.file])


if __name__ == "__main__":
    unittest.main()
