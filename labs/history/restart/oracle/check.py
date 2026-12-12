"""Check the reference with a disposable bare repository and generated blobs."""
import ast
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from reference import reference


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CEILING_DIRECTORIES=str(cls.root.parent),
                   GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                   GIT_AUTHOR_EMAIL="fixture@example.invalid",
                   GIT_COMMITTER_EMAIL="fixture@example.invalid")

        def git(*args, data=b""):
            return subprocess.check_output(
                ["git", "-c", "protocol.allow=never", *args], cwd=cls.root, env=env, input=data
            ).strip().decode("ascii")

        def blob(content):
            return git("hash-object", "-w", "--stdin", data=content)

        def tree(*entries):
            raw = b"".join(f"{mode} {oid}\t".encode() + name + b"\0" for mode, oid, name in entries)
            return git("mktree", "-z", data=raw)

        git("init", "-q", "--bare", "--template=", "--object-format=sha1", ".")
        cls.empty = git("commit-tree", tree(), "-m", "empty")
        # Execution would raise. Parsing must report a class and an async function.
        cls.code = b"raise RuntimeError()\nclass Bird:\n\tpass\nasync def ping(): return 42"
        cls.broken = b"def bad(:\n"
        cls.blob = blob(cls.code)
        nested = tree(("100644 blob", cls.blob, b"deep.py"))
        cls.tree = tree(("100755 blob", cls.blob, b"\xff.py"),
                        ("100644 blob", blob(cls.broken), b"z\t\n.py"),
                        ("100644 blob", blob(b""), b"empty.py"),
                        ("040000 tree", nested, b"lib"),
                        ("120000 blob", blob(b"lib/deep.py"), b"symlink.py"),
                        ("160000 commit", cls.empty, b"submodule.py"),
                        ("100644 blob", cls.blob, b"upper.PY"))
        cls.first = git("commit-tree", cls.tree, "-p", cls.empty, "-m", "add")
        moved = tree(("100644 blob", cls.blob, b"moved.py"))
        cls.second = git("commit-tree", moved, "-p", cls.first, "-m", "rename and delete")

    def test_lines(self):
        values = [len(self.code), 4, 1]
        first = [[b"empty.py".hex(), [0, 0, 0]], [b"lib/deep.py".hex(), values],
                 [b"z\t\n.py".hex(), [len(self.broken), 1, 0]], [b"\xff.py".hex(), values]]
        moved = [[b"moved.py".hex(), values]]
        got = reference(self.root, [self.second.upper(), self.empty, self.first, self.second], "lines")
        self.assertEqual(got, [moved, [], first, moved])
        got[0][0][1][0] = -1
        self.assertEqual(got[-1], moved)

    def test_structure(self):
        outline = ["ok", 3, [["ClassDef", "Bird", 2], ["AsyncFunctionDef", "ping", 4]]]
        with self.assertRaises(SyntaxError) as caught:
            ast.parse(self.broken, filename="<blob>")
        exc = caught.exception
        error = ["syntax", exc.msg, exc.lineno, exc.offset]
        got = reference(self.root, [self.first], "structure")
        self.assertEqual(got, [[[b"empty.py".hex(), ["ok", 0, []]],
                                [b"lib/deep.py".hex(), outline],
                                [b"z\t\n.py".hex(), error], [b"\xff.py".hex(), outline]]])
        self.assertEqual(got, json.loads(json.dumps(got)))

    def test_validation(self):
        self.assertEqual(reference(self.root, [], "lines"), [])
        self.assertEqual(reference(self.root, [self.empty], "structure"), [[]])
        for oid in ("HEAD", self.first[:39], "g" * 40, self.tree, self.blob, "0" * 40):
            with self.subTest(oid=oid), self.assertRaises(ValueError):
                reference(self.root, [oid], "lines")
        with self.assertRaises(ValueError):
            reference(self.root, [], "other")


if __name__ == "__main__":
    unittest.main()
