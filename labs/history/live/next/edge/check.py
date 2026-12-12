"""Check reduced fixtures only. The live workers are never invoked."""

import ast
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import generate as g


SMALL = dict(_NAMES=23, _NODES=67, _FILES=5, _FILE_BYTES=66 * 1024)


def read(root, *args, data=b""):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(root.parent))
    return subprocess.check_output(["git", "--no-pager", "--no-optional-locks",
                                    "--no-replace-objects", "-C", str(root),
                                    "-c", "protocol.allow=never", *args], input=data, env=env)


def snapshot(root, oid):
    listing = read(root, "ls-tree", "-r", "-t", "-z", "--full-tree", oid)
    trees, blobs = {}, {}
    for record in listing.split(b"\0")[:-1]:
        fields, path = record.split(b"\t", 1)
        _, kind, key = fields.split()
        (trees if kind == b"tree" else blobs)[path] = key
    return trees, blobs


def results(root, files):
    # Inspect only the small Python fixtures, without importing any of them.
    rows = sorted(files.items())
    raw = read(root, "cat-file", "--batch", data=b"".join(key + b"\n" for _, key in rows))
    pos = 0
    counts, names = {}, {}
    for path, key in rows:
        end = raw.index(b"\n", pos)
        ident, kind, length = raw[pos:end].split()
        if (ident, kind) != (key, b"blob"):
            raise AssertionError("unexpected object")
        pos = end + 1 + int(length)
        payload = raw[end + 1:pos]
        if raw[pos:pos + 1] != b"\n":
            raise AssertionError("truncated object")
        pos += 1
        counts[path] = len(payload), payload.count(b"\n"), payload.count(b"\t")
        body = ast.parse(payload).body
        if len(body) != 1 or not isinstance(body[0], ast.FunctionDef):
            raise AssertionError("expected one function")
        names[path] = body[0].name
    if pos != len(raw):
        raise AssertionError("unexpected extra data")
    return counts, names


class Checks(unittest.TestCase):
    def examine(self, root, case, ids):
        self.assertEqual(len(set(ids)), 8)
        self.assertEqual(read(root, "rev-parse", "--is-bare-repository"), b"true\n")
        parents = read(root, "rev-list", "--parents", "--reverse", "HEAD").decode().splitlines()
        self.assertEqual(parents, [ids[0], *[b + " " + a for a, b in zip(ids, ids[1:])]])
        for key in ids:
            self.assertRegex(key, "^[0-9a-f]{40}$")
        self.assertTrue(list((root / "objects" / "pack").glob("*.pack")))
        self.assertFalse(list((root / "objects").glob("[a-f0-9][a-f0-9]/*")))

        old_dirs, old_py, old_data = {}, {}, {}
        for index, oid in enumerate(ids):
            dirs, blobs = snapshot(root, oid)
            py = {p: k for p, k in blobs.items() if p.endswith(b".py")}
            data = {p: k for p, k in blobs.items() if p not in py}
            counts, names = results(root, py)
            if case == "metadata":
                n_py, n_data, changed, n_dirs = 3, g._NAMES, 1, 1
            elif case == "directories":
                n_py, n_data, changed = 3, g._NODES, g._NODES
                n_dirs = 1 + (g._NODES + 63) // 64 + 4 * g._NODES
            else:
                n_py, n_data, changed, n_dirs = g._FILES, 0, 0, (g._FILES + 3) // 4
                self.assertEqual({c[0] for c in counts.values()}, {g._FILE_BYTES})
            self.assertEqual((len(py), len(data), len(dirs)), (n_py, n_data, n_dirs))
            self.assertEqual(len(set(py.values())), n_py)
            self.assertEqual(len(set(dirs.values())), n_dirs)
            self.assertTrue(set(dirs.values()).isdisjoint(old_dirs.values()))
            if index:
                self.assertEqual(py.keys(), old_py.keys())
                self.assertEqual(data.keys(), old_data.keys())
                self.assertEqual(sum(data[p] != old_data[p] for p in data), changed)
                n = n_py if case == "transfer" else 1
                self.assertEqual(len(set(py.values()) - set(old_py.values())), n)
                self.assertEqual(sum(counts[p][1] != old_counts[p][1] for p in py), n)
                self.assertEqual(sum(names[p] != old_names[p] for p in py), n)
            old_dirs, old_py, old_data = dirs, py, data
            old_counts, old_names = counts, names

    def test_small_histories(self):
        with patch.multiple(g, **SMALL), TemporaryDirectory() as tmp:
            for case in g.CASES:
                with self.subTest(case=case):
                    root = Path(tmp) / case
                    copy = Path(tmp) / ("repeat-" + case)
                    copy.mkdir()
                    ids = g.create(root, case)
                    self.assertEqual(ids, g.create(copy, case))
                    self.examine(root, case, ids)
                    with self.assertRaises(FileExistsError):
                        g.create(root, case)

    def test_streamed_writes(self):
        sizes = []
        with patch.multiple(g, **SMALL):
            g._history(lambda chunk: sizes.append(len(chunk)), "transfer")
            self.assertGreater(sum(sizes), 8 * g._FILES * g._FILE_BYTES)
        self.assertEqual(max(sizes), 64 * 1024)

    def test_invalid_case(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "unused"
            with self.assertRaises(ValueError):
                g.create(root, "unknown")
            self.assertFalse(root.exists())


if __name__ == "__main__":
    unittest.main()
