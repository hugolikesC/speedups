"""Independent word, seam and ranking checks. No measured runs."""

from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count, permutations
from pathlib import Path
import random
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2]), str(HERE.parent / "histories")]
import controls
import histories
import incremental
import tables
import trial


def frequencies(raw):
    counts = {}
    for word in re.split(rb"[^a-zA-Z_0-9]+", raw):
        if word and word[:1] not in b"0123456789":
            counts[word] = counts.get(word, 0) + 1
    return counts


def rank(names, counts, k):
    return tuple(sorted(range(len(names)), key=lambda i: (-counts.get(names[i], 0), i))[:k])


class Check(unittest.TestCase):
    def seams(self, old, new):
        # The actual implementation can abandon this decomposition on cost.
        # Check its exactness even when that fallback would mask a defect.
        gaps = incremental._gaps(old, new)
        self.assertLessEqual(len(gaps), 4)
        x = y = 0
        for a, b, p, q in gaps:
            self.assertTrue(x <= a <= b <= len(old) and y <= p <= q <= len(new))
            self.assertEqual(old[x:a], new[y:p])
            for raw, i in ((old, a), (old, b), (new, p), (new, q)):
                if 0 < i < len(raw):
                    self.assertIsNone(re.match(rb"[A-Za-z_0-9]", raw[i-1:i]))
            x, y = b, q
        self.assertEqual(old[x:], new[y:])

    def stream(self, names, k, documents):
        method = incremental.make(names, k)
        controls_ = [f(names, k) for f in (controls.direct, controls.split, controls.package)]
        if len(frequencies(documents[0])) == len(names) and tuple(sorted(frequencies(documents[0]))) == names:
            for init in (controls.split_from_first, incremental.from_first):
                ids, fn = init(documents[0], k)
                self.assertEqual(ids, names)
                controls_.append(fn)
        retained, expected = [], []
        previous = None
        for doc in documents:
            if previous is not None:
                self.seams(previous, doc)
            counts = frequencies(doc)
            answer = rank(names, counts, k)
            for fn in (method, *controls_):
                reply = fn(doc)
                self.assertIs(type(reply), tuple)
                self.assertTrue(all(type(i) is int for i in reply))
                self.assertEqual(reply, answer)
                retained.append(reply)
                expected.append(answer)
            self.assertEqual(method.scores, [counts.get(w, 0) for w in names])
            previous = doc
        self.assertEqual(retained, expected)

    def test_types(self):
        make = incremental.make
        for args in (([], 1), ((b"_",), True), (("s",), 1), ((bytearray(b"x"),), 1)):
            with self.assertRaises(TypeError):
                make(*args)
        for args in (((), 1), ((b"_",), 2), ((b"a", b"a"), 1), ((b"_",), 0)):
            with self.assertRaises(ValueError):
                make(*args)
        for word in (b"", b"1x", b"?name", b"_\n", b"\x80", b"a\0b"):
            with self.assertRaises(ValueError):
                make((word,), 1)
        fn = make((b"y", b"z"), 1)
        self.assertEqual(fn(b"z"), (1,))
        for arg in (None, "y", bytearray(b"z"), memoryview(b"z"), 3):
            with self.assertRaises(TypeError):
                fn(arg)
            self.assertEqual(fn(b"z"), (1,))

    def test_bytes(self):
        names = (b"foo", b"_", b"Foo", b"foo9", b"_0", b"x", b"xy", b"y")
        docs = (b"", b"00foo foo9 foo9.9foo\0Foo_Foo FoO_ foo<foo _0 _ _",
                b"foo\xfffoo\x80Foo", b"xy x y", b"xy", b"", b"")
        for k in (1, 3, len(names)):
            self.stream(names, k, docs)
        self.stream(names, 4, tuple(b" " * 199 + b"x" + bytes([c]) + b"y" + b" " * 204
                                    for c in range(256)))
        self.stream((b"Z9", b"_", b"z"), 3,
                    (b"z 9foo _ _ 5_ Z9 123", b"foo foo foo Z9", b"9Z9 z z", b"", b"_"))

    def test_online(self):
        # Forbid consuming another snapshot before answering the current one.
        docs = histories.snapshots()[:5]
        names = tuple(sorted(frequencies(docs[0])))
        for method in trial.METHODS:
            allowed = -1

            def stream():
                for index, doc in enumerate(docs):
                    self.assertLessEqual(index, allowed)
                    yield doc

            answers = trial.run(method, stream())
            for allowed, raw in enumerate(docs):
                self.assertEqual(next(answers), rank(names, frequencies(raw), histories.K))
            with self.assertRaises(StopIteration):
                next(answers)

    def test_cuts(self):
        huge = b"Z" * 12289
        names = (b"a", b"abc", b"b", b"bc", b"abc0", b"_", huge)
        docs = [huge, b" " + huge, b"   " + huge + b"5", huge, huge[:2019] + b" " + huge[2019:]]
        for i in (0, 1, 30, 31, 32, 33, 63, 64, 65, 127, 128, 129, 2047, 2048, 4096):
            before, after = b"." * i, b"-" * (4128-i)
            docs.extend(before + w + after for w in
                        (b"a bc", b"abc", b"0abc", b"abc0", b"_ abc", b"", b"a bc"))
        self.stream(names, 3, docs)

    def test_many_edits(self):
        rng = random.Random(93091)
        names = tuple(b"n%d" % i for i in range(511))
        source = b",".join(rng.choices(names, k=3000))
        docs = [source, b"x" + source[2:-4] + b"Z", source, b"n1 n2 " * 2000,
                b"_x " + b"n1 n2 " * 1998 + b"_", source]
        for t in range(140):
            raw = docs[-1]
            for _ in range(1 + t % 4):
                i = rng.randrange(len(raw)+1)
                end = i + rng.randrange(45)
                insert = rng.choice((b"", rng.randbytes(14), b" ".join(rng.choices(names, k=8))))
                raw = raw[:i] + insert + raw[end:]
            docs.append(raw)
            if t % 28 == 0:
                docs.extend([bytes(bytearray(raw)), b"", source])
        self.assertGreater(len(incremental._gaps(source, docs[1])), 1)
        self.stream(names, 7, docs)

    def test_history(self):
        docs = histories.snapshots()
        names = tuple(sorted(frequencies(docs[0])))
        self.assertEqual(len(names), 176)
        self.stream(names, histories.K, docs)

    def test_work(self):
        docs = histories.snapshots()
        lengths = []
        original_count = incremental._counts

        def observed(raw):
            lengths.append(len(raw))
            return original_count(raw)

        with patch.object(incremental, "_counts", observed):
            list(trial.run("Incremental", docs))
        work = trial.workload(docs)
        self.assertEqual(work["classified_bytes"], sum(lengths))
        self.assertEqual(work["recounts"] + 2 * work["patched"], len(lengths))

    def test_schedule(self):
        schedule = trial.schedule()[1:]
        self.assertEqual(len(schedule), 10)
        pairs = Counter((a, b) for row in schedule for a, b in zip(row, row[1:]))
        self.assertEqual(pairs, Counter(dict.fromkeys(permutations(trial.METHODS, 2), 2)))
        for column in zip(*schedule):
            self.assertEqual(Counter(column), Counter(dict.fromkeys(trial.METHODS, 2)))

    def test_protocol(self):
        # Two temporary records using synthetic clock values only.
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()), \
                patch.object(trial, "LOCK", Path(tmp) / "sources.json"), \
                patch.object(trial, "perf_counter_ns", count(0, 17).__next__):
            trial.main(["--freeze"])
            trial.main(["--check"])
            file1, file2 = [Path(tmp) / n for n in ("one.json", "two.json")]
            env = dict(machine="test", os="mock", python="3.13.0", hash_seed=trial.HASH_SEED)
            with patch.object(trial, "environment", return_value=env):
                trial.main(["--measure", "--out", str(file1)])
                with self.assertRaises(ValueError):
                    trial.main(["--measure", "--out", str(file1)])
            original = trial.read(file1)
            self.assertTrue(all(p == [34, 17] for runs in original["ns"].values() for p in runs))
            other = deepcopy(original)
            other["runtime"]["python"] = "3.15.0"
            other["ns"]["Package"] = [[30, 21]] * 11
            trial.save(file2, other)
            trial.main(["--verify", str(file1), str(file2)])
            trial.main(["--replay", str(file2)])
            report = tables.render([file1, file2])
            self.assertIn("longer than Package", report)
            with self.assertRaises(ValueError):
                tables.render([file2, file1])

            pin, summary = trial.lock(), trial.reference()[0]
            for key in ("pin", "order", "zero", "bool", "missing", "first", "seed"):
                bad = deepcopy(original)
                if key == "pin":
                    bad["manifest"] = "wrong"
                elif key == "order":
                    bad["input"]["order"][2].reverse()
                elif key == "missing":
                    bad["ns"]["Split"].pop()
                elif key == "seed":
                    bad["runtime"]["hash_seed"] = "1"
                else:
                    bad["ns"]["Direct"][1] = {"zero": [0, 0], "bool": [2, True], "first": [1, 2]}[key]
                with self.assertRaises(ValueError):
                    trial.validate(bad, pin, summary)
            with self.assertRaises(ValueError):
                trial.exact([(True,)], [(1,)])
            file1.write_bytes(file1.read_bytes().replace(b'"Direct"', b'"Wrong"'))
            with self.assertRaises(ValueError):
                trial.read(file1)


if __name__ == "__main__":
    unittest.main()
