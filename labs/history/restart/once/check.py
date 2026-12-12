"""Replay synthetic Git plumbing bytes through the actual batch_delta plan."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from batch import _control, batch


def oid(n):
    return f"{n:040x}".encode("ascii")


A, B, C = oid(21), oid(22), oid(23)
DATA = {
    A: b"class First:\n    pass\n\nasync def f():\n\tpass\n",
    B: b"x = 5",
    C: b"def broken(:\n",
}
REV = tuple(oid(i) for i in range(1, 5))
IDS = [c.decode("ascii") for c in REV]
TREES = (oid(11), oid(12), oid(12), oid(11))
FIRST = {b"\xff.py": A, b"a.py": B, b"copy.py": A}
SECOND = {b"\tnew\n.py": A, b"a.py": C}
SNAPSHOTS = (FIRST, SECOND, SECOND, FIRST)


def edge(old, new):
    return old + b" " + new + b"\n"


def delta(before, after):
    # Use reverse order to detect accidentally relying on the Git record order.
    parts = []
    for path in sorted(before.keys() | after.keys(), reverse=True):
        a, b = before.get(path), after.get(path)
        if a == b:
            continue
        kind = b"A" if not a else b"D" if not b else b"M"
        mode = b"100755" if path.startswith(b"\xff") else b"100644"
        fields = (mode if a else b"000000", mode if b else b"000000",
                  a or oid(0), b or oid(0), kind)
        parts.append(b":" + b" ".join(fields) + b"\0" + path + b"\0")
    return b"".join(parts)


class Checks(unittest.TestCase):
    def exercise(self, job, trees, maps):
        revs = REV[:len(trees)]
        edges = [edge(a, b) for a, b in zip((_control.EMPTY, *trees), trees)]
        seen = []

        def read(history, command, *args, data=b""):
            history.calls += 1
            self.assertEqual(history.commits, revs)
            if command == "rev-list":
                self.assertIn("--first-parent", args)
                return b"".join(edge(r, t) for r, t in reversed(list(zip(revs, trees))))
            self.assertEqual(command, "diff-tree")
            self.assertEqual(data, b"".join(edges))
            return b"".join(header + delta(before, after)
                            for header, before, after in zip(edges, ({}, *maps), maps))

        def blobs(history, ids):
            if ids:
                history.calls += 1
            for key in ids:
                seen.append(key)
                yield DATA[key]

        with patch.object(_control.Batch, "_read", read), patch.object(_control.Batch, "blobs", blobs):
            rows, stats = batch(Path("."), IDS[:len(revs)], job)

        # Full per-path recomputation and a JSON round trip form the oracle.
        check = _control.lines if job == "lines" else _control.structure
        expected = [[[path.hex(), check(DATA[m[path]])] for path in sorted(m)] for m in maps]
        self.assertEqual(rows, json.loads(json.dumps(expected)))
        unique = {v for m in maps for v in m.values()}
        self.assertCountEqual(seen, unique)
        self.assertEqual(stats["checks"], len(unique))
        self.assertEqual(stats["payload_bytes"], sum(len(DATA[k]) for k in unique))
        self.assertEqual(stats["paths"], sum(map(len, maps)))
        self.assertEqual(stats["git_calls"], 2 + bool(unique))
        return rows

    def test_windows(self):
        for job in ("lines", "structure"):
            self.exercise(job, TREES, SNAPSHOTS)
            self.exercise(job, TREES[:1], [FIRST])
            self.exercise(job, (oid(14),), [{}])

    def test_cached_results_have_independent_lists(self):
        rows = self.exercise("structure", TREES, SNAPSHOTS)
        rows[0][-1][1][2][0][1] = "changed"
        self.assertEqual(rows[0][-2][1][2][0][1], "First")
        self.assertEqual(rows[-1][-1][1][2][0][1], "First")

    def test_invalid_inputs_before_git(self):
        with patch.object(_control, "run", side_effect=AssertionError("unexpected Git call")):
            for ids, job in (([], "lines"), (["short"], "structure"), (IDS, "invalid")):
                with self.assertRaises(ValueError):
                    batch(Path("."), ids, job)


if __name__ == "__main__":
    unittest.main()
