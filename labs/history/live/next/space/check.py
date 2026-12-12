"""Check the diagnostic with small temporary histories and original workers."""

from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from memory import _diagnostics, measure


LARGE = b"#" + b"x" * 131070 + b"\n"
FILES = [
    {},
    {b"a.py": b"\tx\n", b"omit": b"ignore"},
    {b"a.py": b"\tx\n", b"b.py": b"\tx\n"},
    {b"b.py": LARGE, b"odd\n\xff.py": b"tail"},
    {b"b.py": LARGE, b"odd\n\xff.py": b"tail"},
    {b"renamed.py": LARGE, b"empty.py": b""},
    {b"restored.py": b"\tx\n", b"other.PY": b"omit"},
    {},
]


def create(root):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
               GIT_AUTHOR_EMAIL="fixture@example.invalid",
               GIT_COMMITTER_EMAIL="fixture@example.invalid",
               GIT_AUTHOR_DATE="1700000000 +0000", GIT_COMMITTER_DATE="1700000000 +0000")

    def git(*args, data=b""):
        return subprocess.check_output(["git", "-c", "protocol.allow=never", *args],
                                       input=data, cwd=root, env=env).strip()

    git("init", "--bare", "--quiet", "--template=", "--object-format=sha1", ".")
    revisions = []
    for i, files in enumerate(FILES):
        entries = []
        for name, data in sorted(files.items()):
            oid = git("hash-object", "-w", "--stdin", data=data)
            entries.append(b"100644 blob " + oid + b"\t" + name + b"\0")
        tree = git("mktree", "-z", data=b"".join(entries))
        parent = ["-p", revisions[-1]] if revisions else []
        commit = git("commit-tree", tree.decode(), *parent, "-m", f"fixture {i}")
        revisions.append(commit.decode("ascii"))
    return revisions


def expected(plan):
    answers, stats = [], []
    previous, prior_tree = set(), None
    git = requests = 0
    for files in FILES:
        selected = {p: v for p, v in files.items() if p.endswith(b".py")}
        pairs = [[p.hex(), [len(body), body.count(b"\n") + int(bool(body) and
                  not body.endswith(b"\n")), body.count(b"\t")]]
                 for p, body in sorted(selected.items())]
        answers.append(json.dumps(pairs, separators=(",", ":")).encode() + b"\n")
        distinct = set(selected.values())
        missing = distinct - previous
        row = dict(paths=len(pairs), checks=len(missing), payload_bytes=sum(map(len, missing)))
        if plan == "tree":
            read = int(files != prior_tree)
            requests += 1 + read + len(missing)
            row.update(trees_read=read, tree_bytes=read * sum(28 + len(p) for p in files),
                       trees_held=1, git_total=1, requests_total=requests)
        else:
            git += 1 + bool(missing)
            row.update(git_total=git)
        stats.append(row)
        previous, prior_tree = distinct, files

    def fingerprint(data):
        return [len(data), sha256(data).hexdigest()]

    return [fingerprint(a) for a in answers], fingerprint(b"".join(answers)), stats


class Diagnostic(unittest.TestCase):
    def test_original_workers(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            revs = create(root)
            for plan in ("memory", "tree"):
                with self.subTest(plan=plan):
                    data = measure(root, revs, plan)
                    snapshots, total, work = expected(plan)
                    self.assertEqual(data["plan"], plan)
                    self.assertEqual(data["snapshots"], snapshots)
                    self.assertEqual(data["all"], total)
                    self.assertEqual(data["work"], work)
                    self.assertEqual(json.loads(json.dumps(data)), data)
                    self.assertGreaterEqual(data["peak_bytes"], len(LARGE))
                    self.assertLessEqual(0, data["final_bytes"])
                    self.assertLessEqual(data["final_bytes"], data["peak_bytes"])
            with self.assertRaises(RuntimeError):
                measure(root, revs[:-1] + ["0" * 40], "tree")

    def test_preflight(self):
        ids = ["a" * 40] * 8
        for revs in (ids[:-1], ids * 2, ids[:-1] + ["A" * 40], ids[:-1] + ["HEAD"]):
            with self.assertRaises(ValueError):
                measure(Path("unused"), revs, "memory")
        with self.assertRaises(ValueError):
            measure(Path("unused"), ids, "other")

    def test_reports(self):
        line = b'live-work {"paths":0,"checks":0,"payload_bytes":0,"git_total":1}\n'
        log = line * 8
        good = b"live-space 12 18\n"
        self.assertEqual(_diagnostics(BytesIO(log + good), [0] * 8)[1:], (12, 18))
        for bad in (log, log + good * 2, log + line + good, line * 7 + good,
                    log + b"live-space 90 80\n", log + b"live-space -1 5\n",
                    log.replace(b'"paths":0', b'"paths":1') + good):
            with self.assertRaises(ValueError):
                _diagnostics(BytesIO(bad), [0] * 8)


if __name__ == "__main__":
    unittest.main()
