"""Set SPEEDUPS_BUILD_FASTWORDS=1 for built engines and SPEEDUPS_STRESS_FASTWORDS=1 for longer streams."""
from collections import Counter
from itertools import product
import os
from pathlib import Path
from random import Random
import re
import sys
import sysconfig
from tempfile import TemporaryDirectory
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

from speedups import fastdiff, fasttop, fastwords, words


SUPPORTED = (sys.implementation.name == "cpython" and sys.version_info >= (3, 10)
             and sys.platform in ("darwin", "linux")
             and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1"))
REQUESTED = os.environ.get("SPEEDUPS_BUILD_FASTWORDS") == "1"
STRESS = os.environ.get("SPEEDUPS_STRESS_FASTWORDS") == "1"
MODES = tuple(product((False, True), repeat=3))


def unexpected(*args, **kwargs):
    raise AssertionError("unexpected compiler, loader or user hook")


class Data(bytes):
    __hash__ = __getitem__ = __len__ = __eq__ = unexpected


class Flag(int):
    __bool__ = __index__ = unexpected


def bind(paths, mode):
    aligned, diff, top = mode
    return fastwords.load(paths[0] if diff else None, paths[1] if top else None,
                          native_diff=diff, native_top=top, aligned=aligned)


def counts(raw):
    # Consume the entire ASCII run before deciding whether a leading digit excludes it.
    return Counter(word for word in re.findall(rb"[A-Za-z_0-9]+", raw) if not word[:1].isdigit())


def revisions(n, seed, rounds):
    rng = Random(seed)
    names = tuple(b"col_%d" % i for i in range(n))
    raw = b"|".join(names)
    yield raw
    for step in range(rounds):
        if step % 17 == 0:
            raw = b" ".join(rng.choices(names, k=n))
        for _ in range(1 + step % 4):
            pos = rng.randrange(len(raw)+1)
            end = pos + rng.randrange(64)
            insert = rng.choice((b"", b"_7", rng.randbytes(33), b" ".join(rng.choices(names, k=9))))
            raw = raw[:pos] + insert + raw[end:]
        yield raw
        if step % 13 == 0:
            yield bytes(bytearray(raw))
            yield b""
            yield raw


class ConfigurationTests(unittest.TestCase):
    def test_strict_options_and_disabled_paths(self):
        with (patch.object(fastdiff, "load", side_effect=unexpected),
              patch.object(fasttop, "load", side_effect=unexpected)):
            for flag in ("aligned", "native_diff", "native_top"):
                for bad in (1, 0, Flag(1), None, "yes", [], 1.0):
                    with self.assertRaises(TypeError):
                        fastwords.load(None, None, **{flag: bad})
            with self.assertRaises(TypeError):
                fastwords.load(None, None, True)
            cls = fastwords.load(object(), object(), native_top=False, native_diff=False)
            self.assertEqual(cls.from_first(b"c b c", 1).apply(b"b"), (0,))

    def test_existing_files(self):
        with TemporaryDirectory() as tmp, patch("subprocess.run", side_effect=unexpected):
            sentinel = Path(tmp)/"keep"
            sentinel.write_bytes(b"original")
            with self.assertRaises(ValueError):
                fastwords.build(tmp)
            self.assertEqual(sentinel.read_bytes(), b"original")
            self.assertEqual(list(Path(tmp).iterdir()), [sentinel])

    def test_each_backend_is_local_to_its_class(self):
        old = words.TopK, words._plan, words.WordRanking.apply, fastdiff.bounds
        calls = Counter()

        def tracking(name, original):
            def counted(*args):
                calls[name] += 1
                return original(*args)
            return counted

        diff = SimpleNamespace(bounds=tracking("diff", fastdiff.bounds))
        with (patch.object(fastdiff, "load", return_value=diff),
              patch.object(fasttop, "load", return_value=tracking("top", words.TopK))):
            classes = {mode: bind(("d", "t"), mode) for mode in MODES}
        pad = b"." * 256
        first = pad + b"x x" + pad
        second = pad + b"y y" + pad
        with patch.object(words, "_plan", tracking("python", words._plan)):
            for (_, use_diff, use_top), cls in [*classes.items(), ((False, False, False), words.WordRanking)]:
                calls.clear()
                item = cls.from_first(raw=first+b" y", k=1)
                self.assertEqual(item.apply(second), (1,))
                self.assertEqual(bool(calls["diff"]), use_diff)
                self.assertEqual(bool(calls["top"]), use_top)
                self.assertEqual(bool(calls["python"]), not use_diff)
        self.assertEqual(old, (words.TopK, words._plan, words.WordRanking.apply, fastdiff.bounds))


class WordChecks:
    def stream(self, vocabulary, k, docs):
        engines = {mode: cls(vocabulary=vocabulary, k=k) for mode, cls in self.classes.items()}
        saved = []
        for step, raw in enumerate(docs):
            freq = counts(raw)
            totals = [freq[key] for key in vocabulary]
            expected = tuple(sorted(range(len(totals)), key=lambda i: (-totals[i], i))[:k])
            for mode, engine in engines.items():
                with self.subTest(step=step, n=len(vocabulary), k=k, mode=mode):
                    actual = engine.apply(document=raw)
                    self.assertIs(type(actual), tuple)
                    self.assertTrue(all(type(i) is int for i in actual))
                    self.assertEqual(actual, expected)
                    # A corrupted score below the cutoff can be invisible in the IDs.
                    self.assertEqual(engine._cache[1], totals)
                    saved.append((actual, expected))
        for item in engines.values():
            self.assertIsNone(item.clear())
            self.assertEqual(item.vocabulary, vocabulary)
            self.assertEqual(item.apply(b""), tuple(range(k)))
        for reply, answer in saved:
            self.assertEqual(reply, answer)

    def test_vocabulary_and_reset(self):
        raw = b"z9 Z A _a 0z9 2a _9 z9 a\x80Z _a \xff_ 9A"
        names = (b"A", b"Z", b"_", b"_9", b"_a", b"a", b"z9")
        for mode, cls in self.classes.items():
            with self.subTest(mode=mode):
                rank = cls.from_first(raw=raw, k=4)
                self.assertIs(type(rank), cls)
                self.assertEqual(rank.vocabulary, names)
                with self.assertRaises(AttributeError):
                    rank.vocabulary = ()
                saved = rank.apply(bytes(bytearray(raw)))
                self.assertEqual(saved, (1, 4, 6, 0))
                self.assertEqual(rank.apply(b"added "*101 + b"a z9"), (5, 6, 0, 1))
                for _ in range(2):
                    self.assertIsNone(rank.clear())
                self.assertEqual(rank.apply(b""), (0, 1, 2, 3))
                self.assertEqual(rank.apply(b"_9 3a 0_"), (3, 0, 1, 2))
                self.assertEqual(rank.vocabulary, names)
                self.assertEqual(rank.apply(raw), saved)
                self.assertEqual(saved, (1, 4, 6, 0))

    def test_rejected_calls_preserve_answers(self):
        for cls in self.classes.values():
            for names in ((), (b"",), (b"9x",), (b"_\xff",), (b"x", b"x")):
                with self.assertRaises(ValueError):
                    cls(names, 1)
            for names in ([b"x"], (Data(b"ok"),), ("name",)):
                with self.assertRaises(TypeError):
                    cls(names, 1)
            for k in (False, True, None, 1.0, Flag(1), 0, -2, 3, 1 << 180):
                error = ValueError if type(k) is int else TypeError
                with self.assertRaises(error):
                    cls.from_first(b"a b 0foo", k)
                with self.assertRaises(error):
                    cls((b"b", b"a"), k)
            for doc in (b"", b"\xff 9_ 1X"):
                with self.assertRaises(ValueError):
                    cls.from_first(doc, 1)
            item = cls((b"b", b"a"), 1)
            for raw in (None, "b", bytearray(b"b"), Data(b"b"), memoryview(b"b")):
                self.assertEqual(item.apply(b"a a"), (1,))
                with self.assertRaises(TypeError):
                    item.apply(raw)
                with self.assertRaises(TypeError):
                    cls.from_first(raw, 1)
                self.assertEqual(item.apply(b"a a"), (1,))

    def test_joined_split_and_shifted_words(self):
        giant = b"W"*8193
        names = (b"y", b"x", b"xy", b"_", b"x9y", b"x_y", giant, b"W", b"Y")
        docs = [b"", b"", bytes(range(256)), giant, b"9"+giant, b"\0"+giant,
                giant[:2048]+b" "+giant[2048:], giant, giant+b"x", b""]
        for width in (31, 32, 33, 127, 128, 129, 1535, 1536, 1537):
            head, tail = b"!"*width, b" "*(1792-width)
            docs.extend(head+middle+tail for middle in
                        (b"x y", b"xy", b"9xy", b"x9y", b"x_y", b"x\0y", b"x\xffY", b"", b"xy"))
        self.stream(names, len(names), docs)

    def test_repeated_sections(self):
        names = (b"b", b"a", b"z", b"aa", b"b7", b"_", b"X")
        section = b"b7 a!b X aa, _ a b z\n"*73
        raw = section*4
        docs = [raw, b"z!"+raw[2:-2]+b"b!", raw, section*3, section*5,
                b"b "*33 + raw[35:-2]+b"aa", raw, b"_"+raw, raw+b"z", raw,
                b" ".join([b"aa", section, b"X", section, b"b", section, b"_"]), raw]
        for k in (1, 3):
            self.stream(names, k, docs)

    def test_many_ids_and_transitions(self):
        n = 291
        names = tuple(b"col_%d" % i for i in reversed(range(n)))
        self.stream(names, 11, revisions(n, 37, 35))

    @unittest.skipUnless(STRESS, "set SPEEDUPS_STRESS_FASTWORDS=1 for extended checks")
    def test_stress(self):
        for n, k in ((257, 1), (512, 32), (1025, 1025), (4097, 127)):
            names = tuple(b"col_%d" % i for i in range(n))
            self.stream(names, k, revisions(n, 710 + k, 80))


class PortableTests(WordChecks, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.classes = {m: bind((None, None), m) for m in MODES if not any(m[1:])}


@unittest.skipUnless(SUPPORTED and REQUESTED, "set SPEEDUPS_BUILD_FASTWORDS=1 on supported CPython")
class NativeTests(WordChecks, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory(prefix="word ranking ")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve() / "both binaries"
        cls.paths = fastwords.build(cls.root)
        cls.classes = {mode: bind(cls.paths, mode) for mode in MODES}

    def test_loader_and_release(self):
        suffix = sysconfig.get_config_var("EXT_SUFFIX")
        self.assertIs(type(self.paths), tuple)
        self.assertEqual([p.name for p in self.paths], ["_fastdiff"+suffix, "_fasttop"+suffix])
        self.assertTrue(all(p.is_file() and p.is_absolute() and self.root in p.parents for p in self.paths))
        with self.assertRaises(ValueError):
            fastwords.load(*reversed(self.paths))
        with self.assertRaises(ValueError):
            fastwords.build(self.root)
        aliases = {s: ModuleType(s) for s in ("_fastdiff", "_fasttop", "speedups._fastdiff", "speedups._fasttop")}
        paths = sys.path.copy()
        with patch.dict(sys.modules, aliases), patch("subprocess.run", side_effect=unexpected):
            make = fastwords.load(*map(str, self.paths))
            self.assertEqual(make((b"b", b"a"), 1).apply(b"a"), (1,))
            self.assertEqual(paths, sys.path)
            for name in aliases:
                self.assertIs(sys.modules[name], aliases[name])
        raw = b"z a "*int("3105")
        before = sys.getrefcount(raw)
        for cls in self.classes.values():
            item = cls.from_first(raw, 2)
            self.assertEqual(item.apply(raw), (0, 1))
            item.clear()
            self.assertEqual(sys.getrefcount(raw), before)


if __name__ == "__main__":
    unittest.main()
