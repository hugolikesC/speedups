"""Replay the catalog graph on a temporary synthetic SHA-1 object database."""

from hashlib import sha256
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import catalog


class Repo:
    def __init__(self, root):
        self.cmd = ["git", "--no-pager", "--no-optional-locks", "--no-replace-objects",
                    "-C", str(root), "-c", "protocol.allow=never", "-c", "core.fsmonitor=false"]
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_NO_LAZY_FETCH="1", GIT_CEILING_DIRECTORIES=str(root.parent),
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "-q", "--bare", "--template=", "--object-format=sha1")

    def git(self, *args, data=b""):
        return subprocess.check_output([*self.cmd, *args], env=self.env, input=data).strip()

    def blob(self, body):
        return self.git("hash-object", "-w", "--stdin", data=body)

    def tree(self, entries):
        lines, subdirs = [], {}
        for path, (mode, key) in entries.items():
            name, slash, rest = path.partition(b"/")
            if slash:
                subdirs.setdefault(name, {})[rest] = mode, key
            else:
                kind = b"commit" if mode == b"160000" else b"blob"
                lines.append(mode + b" " + kind + b" " + key + b"\t" + name + b"\0")
        for subdir, members in subdirs.items():
            lines.append(b"040000 tree " + self.tree(members) + b"\t" + subdir + b"\0")
        return self.git("mktree", "-z", data=b"".join(lines))

    def commit(self, entries):
        who = b"Fixture <fixture@example.invalid> 1700000000 +0000\n"
        body = b"tree " + self.tree(entries) + b"\nauthor " + who + b"committer " + who + b"\n\ncase\n"
        return self.git("hash-object", "-w", "-t", "commit", "--stdin", data=body).decode("ascii")


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name).resolve()
        repo = Repo(cls.root)
        cls.empty = repo.commit({})
        a, b, c = map(repo.blob, (b"\0\xff", b"binary\n", b""))
        cls.a = a
        deep = b"pkg/deep/\xff\t\n.txt"
        cls.deep = deep
        files = {
            b"a": (b"100644", a),
            b"pkg/leaf": (b"100755", b),
            deep: (b"100644", a),
            b"pkg2/note": (b"100644", c),
            b"pkg2/copy": (b"100644", c),
            b"ignored.py": (b"120000", b),
            b"module": (b"160000", cls.empty.encode("ascii")),
        }
        cls.first = repo.commit(files)
        cls.edit = repo.commit({**files, b"pkg2/note": (b"100644", b)})
        cls.ignored = repo.commit({**files, b"ignored.py": (b"120000", c)})
        files[deep] = b"100755", a
        cls.chmod = repo.commit(files)
        files[b"pkg/new/place/b"] = files.pop(deep)
        cls.moved = repo.commit(files)
        del files[b"pkg2/note"], files[b"pkg2/copy"]
        files[b"pkg2"] = b"100644", c
        cls.replace = repo.commit(files)
        cls.big = repo.commit({f"data/part-{k}".encode(): (b"100644", a) for k in range(180)})

    def run_graph(self, ids):
        (initial, nodes, targets, frames), answers = catalog.build(self.root, ids)
        self.assertEqual((len(frames), len(answers), frames[0]), (len(ids), len(ids), {}))
        for seq in initial, nodes, targets:
            self.assertIs(type(seq), tuple)
        self.assertTrue(all(type(v) is bytes for v in initial))
        current = list(initial)
        for edits, expected in zip(frames, answers, strict=True):
            self.assertIs(type(edits), dict)
            for i, data in edits.items():
                self.assertTrue(type(i) is int and 0 <= i < len(initial))
                self.assertIs(type(data), bytes)
                self.assertNotEqual(current[i], data)
                current[i] = data
            values = current.copy()
            for fn, refs in nodes:
                self.assertIs(type(refs), tuple)
                self.assertTrue(all(type(p) is int and 0 <= p < len(values) for p in refs))
                v = fn(*(values[p] for p in refs))
                self.assertIn(type(v), (int, str, bytes))
                if type(v) is int:
                    self.assertTrue(0 <= v < 2**63)
                values.append(v)
            self.assertTrue(all(type(p) is int and 0 <= p < len(values) for p in targets))
            self.assertEqual(tuple(values[i] for i in targets), expected)
        return initial, nodes, targets, frames, answers

    def test_sparse_and_full_changes(self):
        ids = [self.first, self.ignored, self.chmod, self.moved, self.replace,
               self.replace, self.empty, self.edit, self.first]
        with patch.dict(os.environ, {"GIT_DIR": str(self.root / "unrelated")}):
            initial, nodes, targets, frames, rows = self.run_graph(ids)
        self.assertEqual((len(initial), len(nodes), len(targets)), (4, 16, 4))
        self.assertEqual([set(f) for f in frames],
                         [set(), set(), {2}, {1, 2}, {0, 3}, set(), {0, 1}, {0, 1, 2, 3}, {3}])
        self.assertEqual(rows[0], rows[1])
        self.assertEqual(rows[0], rows[-1])
        self.assertEqual(rows[4], rows[5])
        self.assertNotEqual(rows[7][0], rows[0][0])
        counts = [r.split("\t")[1:3] for r in rows[0]]
        self.assertEqual(counts, [["5", "1"], ["2", "1"], ["1", "0"], ["2", "0"]])
        self.assertEqual(rows[3][2].split("\t")[1:3], ["0", "0"])

        record = self.deep.hex().encode() + b"\t100644\t" + self.a + b"\n"
        self.assertEqual(initial[2], record)
        label = b"pkg/deep".hex()
        digest = sha256(b"catalog-v1\0" + label.encode() + b"\0" + record + b"\0").hexdigest()
        self.assertEqual(rows[0][2], f"{label}\t1\t0\t{digest}")

        prefix = self.run_graph(ids[:1])
        self.assertEqual(prefix[0], initial)
        self.assertEqual([p for _, p in prefix[1]], [p for _, p in nodes])
        self.assertEqual(prefix[2], targets)
        self.assertEqual(prefix[4], rows[:1])

    def test_empty_first_and_large_records(self):
        initial, nodes, targets, frames, rows = self.run_graph(
            [self.empty, self.big, self.first, self.empty])
        self.assertEqual((initial, len(nodes), targets), ((b"",), 4, (4,)))
        self.assertGreater(len(frames[1][0]), 4096)
        self.assertEqual(rows[1][0].split("\t")[1:3], ["180", "0"])
        self.assertEqual(rows[0], rows[-1])
        self.assertEqual(rows[0], ("\t0\t0\t" + sha256(b"catalog-v1\0\0\0").hexdigest(),))

    def test_changes_survive_a_constant_digest(self):
        # Deliberately make all summaries collide while changing a selected blob.
        class Constant:
            def __init__(self, data):
                pass

            def update(self, data):
                pass

            def digest(self):
                return bytes(32)

        with patch.object(catalog, "sha256", Constant):
            _, _, _, frames, rows = self.run_graph([self.first, self.edit])
        self.assertEqual(rows[0], rows[1])
        self.assertEqual(set(frames[1]), {3})

    def test_requires_anchor(self):
        for ids in ([], ["HEAD"], ["0" * 39], ["A" * 40]):
            with self.assertRaises(ValueError):
                catalog.build(self.root, ids)


if __name__ == "__main__":
    unittest.main()
