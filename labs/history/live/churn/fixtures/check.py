"""Small synthetic test of the import against independent Git object hashing."""

import ast
from hashlib import sha1
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from make import create


def oid(kind, data):
    header = b"%s %d\0" % (kind, len(data))
    return sha1(header + data).digest()


def expected(width):
    # Rebuild every *complete* snapshot from the last edit index for each
    # path. These bytes contain no fast-import syntax, marks or inline deltas.
    commits = []
    seen = set()
    prior = {}
    for r in range(8):
        current = {}
        directories = []
        for group in range(8):
            entries = []
            for slot in range(4):
                i = 4 * group + slot
                v = r if width == 32 else group if slot == 0 and group <= r else 0
                name = "function_%02d_v%d" % (i, v)
                lines = ["VALUE = %d" % (32 * v + i), "", "", "def %s():" % name,
                         "    return VALUE", "", "#"] + [""] * (3 + v)
                module = ("\n".join(lines) + "\n").encode("ascii")
                module = module.replace(b"#", b"#" + b"x" * (4096 - len(module)))
                if len(module) != 4096 or module.count(b"\n") != 10 + v or b"\t" in module:
                    raise AssertionError("incorrect source size or counts")
                assign, function = ast.parse(module).body
                if assign.value.value != 32 * v + i or function.name != name or function.lineno != 4:
                    raise AssertionError("incorrect module")
                current[i] = oid(b"blob", module)
                entries.append((b"100644 module_%02d.py\0" % i) + current[i])
            directories.append((b"40000 group_%02d\0" % group) + oid(b"tree", b"".join(entries)))
        changed = {i for i in current if prior.get(i) != current[i]}
        if len(changed) != (width if r else 32) or any(current[i] in seen for i in changed):
            raise AssertionError("wrong number of edits or old content reused")
        seen.update(current.values())
        if len(seen) != 32 + r * width:
            raise AssertionError("non-distinct edits")
        prior = current
        tree = oid(b"tree", b"".join(directories)).hex()
        headers = ["tree " + tree]
        if commits:
            headers.append("parent " + commits[-1])
        person = "Fixture <fixture@example.invalid> %d +0000" % (1_700_000_000 + r)
        headers += ["author " + person, "committer " + person, "", "Fixture %d" % r, ""]
        commits.append(oid(b"commit", "\n".join(headers).encode("ascii")).hex())
    return commits


class Fixtures(unittest.TestCase):
    def test_import(self):
        with TemporaryDirectory() as tmp:
            parent = Path(tmp)
            for width in (1, 32):
                path = parent / ("width %d.git" % width)
                expected_ids = expected(width)
                with patch.dict(os.environ, {"GIT_DIR": str(parent / "wrong"),
                                             "GIT_OBJECT_DIRECTORY": str(parent / "wrong")}):
                    ids = create(path, 4096, width)
                self.assertFalse((parent / "wrong").exists())
                self.assertEqual(ids, expected_ids)
                env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
                env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
                git = ["git", "--git-dir=."]
                self.assertEqual(subprocess.check_output([*git, "rev-parse", "--is-bare-repository"],
                                                         cwd=path, env=env), b"true\n")
                self.assertEqual((path / "HEAD").read_bytes(), b"ref: refs/heads/main\n")
                subprocess.run([*git, "fsck", "--strict", "--full", "--no-progress"],
                               cwd=path, env=env, check=True)

    def test_repeat(self):
        with TemporaryDirectory() as tmp:
            parent = Path(tmp)
            self.assertEqual(create(parent / "a.git", 4096, 1),
                             create(parent / "b.git", 4096, 1))

    def test_refusal(self):
        with TemporaryDirectory() as tmp:
            parent = Path(tmp)
            for size, width in ((4095, 1), (4096.0, 1), (4096, 2), (4096, True)):
                with self.assertRaises(ValueError):
                    create(parent / "invalid", size, width)
            self.assertEqual(list(parent.iterdir()), [])
            with self.assertRaises(FileExistsError):
                create(parent, 4096, 1)
            self.assertEqual(list(parent.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
