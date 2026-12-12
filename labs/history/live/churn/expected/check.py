"""Small disposable Git fixtures with exact expected answers for every path."""
import ast
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from reference import checks, receive, reference


def sample(i, revision):
    kind, pattern = [("ClassDef", "class Café_{}:"), ("FunctionDef", "def f_{}():"),
                     ("AsyncFunctionDef", "async def ping_{}():")][i % 3]
    declaration = pattern.format(f"{i}_{revision}")
    name = declaration.split()[-1].split("(")[0].rstrip(":")
    prefix = f"raise RuntimeError()\n{declaration}\n\tpass\n#".encode()
    trailing = revision + 1 if i else 0
    data = prefix.ljust(4096 - trailing, b"x") + b"\n" * trailing
    return data, [4096, 3 + max(1, trailing), 1], ["ok", 2, [[kind, name, 2]]]


def fixture(root, width, fault=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_CEILING_DIRECTORIES=str(root.parent))

    def git(*args, data=None):
        return subprocess.check_output(["git", "-c", "protocol.allow=never", *args],
                                       cwd=root, input=data, env=env)

    git("init", "-q", "--bare", "--template=", "--object-format=sha1", ".")
    commands = bytearray()
    expected = {"lines": [], "structure": []}
    current = [0] * 32
    for r in range(8):
        commands.extend(f"commit refs/heads/main\nmark :{r + 1}\n".encode())
        commands.extend(b"committer Fixture <fixture@example.invalid> 1700000000 +0000\n")
        commands.extend(b"data 4\ntest\n")
        if r:
            commands.extend(f"from :{r}\n".encode())
        commands.extend(b"deleteall\n")
        if width == 32:
            current = [r] * 32
        else:
            current[4 * r] = r
        if r == 2 and fault == "revert":
            current[4], current[8] = 0, 0  # One edit, but the original blob returns.
        rows = {"lines": [], "structure": []}
        for i in range(32):
            path = f"group{i // 4}/file{i}.py".encode()
            if i == 2:
                path = b"group0/\xff.py"
            if r == 2 and fault == "rename" and not i:
                path = b"group0/other.py"
            body, counts, outline = sample(i, current[i])
            mode = b"100755" if i % 2 else b"100644"
            commands.extend(b"M " + mode + b" inline " + path + b"\ndata 4096\n" + body + b"\n")
            rows["lines"].append([path.hex(), counts])
            rows["structure"].append([path.hex(), outline])
        commands.extend(b"\n")
        for job in rows:
            text = json.dumps(sorted(rows[job]), separators=(",", ":"))
            expected[job].append((text + "\n").encode("ascii"))
    git("fast-import", "--quiet", "--done", data=bytes(commands) + b"done\n")
    ids = git("rev-list", "--reverse", "refs/heads/main").decode().splitlines()
    return ids, expected


class Checks(unittest.TestCase):
    def run_case(self, width, fault=None):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        ids, expected = fixture(root, width, fault)
        return root, ids, expected

    def test_valid_snapshots(self):
        for width in (1, 32):
            with self.subTest(width=width):
                root, ids, expected = self.run_case(width)
                self.assertEqual(reference(root, ids, 4096, width), expected)

    def test_wrong_parameters(self):
        root, ids, _ = self.run_case(1)
        for edits, size, commits in ((32, 4096, ids), (1, 131072, ids), (1, 4096, ids[:-1]),
                                     (1, 4096, ids[:7] + ids[:1]), (1, 4096, ids[:7] + ["HEAD"])):
            with self.assertRaises(ValueError):
                reference(root, commits, size, edits)

    def test_invalid_edits(self):
        for fault, message in (("revert", "reused"), ("rename", "paths")):
            root, ids, _ = self.run_case(1, fault)
            with self.assertRaisesRegex(ValueError, message):
                reference(root, ids, 4096, 1)

    def test_error_paths(self):
        with self.assertRaises(SyntaxError) as caught:
            ast.parse(b"def (", filename="<blob>")
        exc = caught.exception
        self.assertEqual(checks(b"def ("), ([5, 1, 0], ["syntax", exc.msg, exc.lineno, exc.offset]))
        with self.assertRaisesRegex(ValueError, "ID mismatch"):
            receive(BytesIO(b"0" * 40 + b" blob 1\na\n"), b"0" * 40, b"blob", 1)


if __name__ == "__main__":
    unittest.main()
