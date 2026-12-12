"""Run locally with python3 -B -m unittest -v test_lines."""

import asyncio
import io
import json
import random
import unittest

if __package__:
    from .consumer import FeedConsumer
    from .lines import (
        LineLimitError, LineReader, NDJSONError, UnterminatedLineError,
        aiter_lines, iter_lines, iter_ndjson,
    )
else:
    from consumer import FeedConsumer
    from lines import (
        LineLimitError, LineReader, NDJSONError, UnterminatedLineError,
        aiter_lines, iter_lines, iter_ndjson,
    )


def reference(raw, errors="strict"):
    with io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8", errors=errors, newline=None) as f:
        return [line.removesuffix("\n") for line in f]


def one_byte(raw):
    return (raw[i:i+1] for i in range(len(raw)))


class LineTests(unittest.TestCase):
    def test_each_split_against_text_io(self):
        for text in ("", "\n", "\r", "\r\n", "\n\r", "tail", "\r\r\n\nend\r",
                     "\ufeffa\x00\n\r\nb\rc\n", "雪\r\n🍀\nΔ\rمرحبا", "x\u2028y\x85z"):
            raw = text.encode()
            expected = reference(raw)
            self.assertEqual(list(iter_lines(one_byte(raw))), expected)
            for i in range(len(raw) + 1):
                chunks = [b"", raw[:i], b"", raw[i:], b""]
                with self.subTest(text=text, cut=i):
                    self.assertEqual(list(iter_lines(chunks)), expected)
                    self.assertEqual(list(iter_lines(chunks, keep_empty=False)), list(filter(bool, expected)))

    def test_random_many_splits(self):
        rng = random.Random(417)
        alphabet = ("\r", "\n", "\r\n", "🍀", "\t", "e\u0301", "雪", "x", " ")
        for _ in range(100):
            raw = "".join(rng.choices(alphabet, k=150)).encode()
            cuts = sorted([0, len(raw)] + rng.choices(range(len(raw) + 1), k=50))
            chunks = [raw[i:j] for i, j in zip(cuts, cuts[1:])]
            self.assertEqual(list(iter_lines(chunks)), reference(raw))

    def test_handles_mutable_inputs_and_pending_cr(self):
        reader = LineReader()
        self.assertEqual(reader.feed(bytearray(b"abc\r")), ["abc"])
        self.assertEqual(reader.feed(b""), [])
        self.assertEqual(reader.feed(memoryview(b"\n\r\ndef")), [""])
        self.assertEqual(reader.finish(), ["def"])
        self.assertEqual(reader.finish(), [])
        with self.assertRaises(RuntimeError):
            reader.feed(b"late")

    def test_limits_ignore_delimiters_but_count_wire_bytes(self):
        row = "🍀".encode()
        for eol in (b"\r\n", b"\r", b"\n"):
            self.assertEqual(list(iter_lines([row+eol], max_line_bytes=4)), ["🍀"])
            self.assertEqual(list(iter_lines(one_byte(row+eol), max_line_bytes=4)), ["🍀"])
            with self.assertRaises(LineLimitError):
                list(iter_lines([row+eol], max_line_bytes=3))
        self.assertEqual(list(iter_lines([b"\r\n\n\r"], max_line_bytes=0)), ["", "", ""])
        with self.assertRaises(LineLimitError):
            list(iter_lines([b"x"], max_line_bytes=0, eof="drop"))
        r = LineReader(max_line_bytes=4)
        self.assertEqual(r.feed(b"1234"), [])
        with self.assertRaises(LineLimitError):
            r.feed(b"5")
        with self.assertRaises(RuntimeError):
            r.finish()

    def test_fragmented_long_line(self):
        raw = ("⭐" * 25000).encode()
        self.assertEqual(list(iter_lines(one_byte(raw+b"\r\nend"), max_line_bytes=len(raw))),
                         [raw.decode(), "end"])
        self.assertEqual(list(iter_lines([raw+b"\r\nend"], max_line_bytes=len(raw))),
                         [raw.decode(), "end"])

    def test_bounded_native_blocks(self):
        # The CRLF straddles the 128-byte block boundary. The Unicode scalar
        # below straddles a source chunk, after several complete native blocks.
        prefix = b"begin\n" + b"a"*127 + b"\r\n" + b"b\r\nc\n\r"*12000
        raw = prefix + "雪".encode() + b"\r\nend"
        expected = reference(raw)
        for chunks in ([raw], [raw[:-6], raw[-6:]], [raw[:-4], b"", raw[-4:]]):
            self.assertEqual(list(iter_lines(chunks, max_line_bytes=128)), expected)
            self.assertEqual(list(iter_lines(chunks, keep_empty=False)), list(filter(bool, expected)))
        with self.assertRaises(LineLimitError):
            list(iter_lines([prefix[:512], b"x"*129], max_line_bytes=128))

    def test_deferred_decoding_inside_batch(self):
        rows = iter_lines([b"one\ntwo\n" + b"x"*200 + b"\n\xff\n"])
        self.assertEqual([next(rows), next(rows), next(rows)], ["one", "two", "x"*200])
        with self.assertRaises(UnicodeDecodeError):
            next(rows)

    def test_bad_utf8_and_eof_policies(self):
        broken = b"ok\n\xffab\r\n\xe2\x82"
        self.assertEqual(list(iter_lines(one_byte(broken), errors="replace")), reference(broken, "replace"))
        with self.assertRaises(UnicodeDecodeError):
            list(iter_lines([broken]))
        self.assertEqual(list(iter_lines([b"a\n\xf0"], eof="drop")), ["a"])
        with self.assertRaises(UnicodeDecodeError):
            list(iter_lines([b"a\n\xf0"], eof="emit"))
        with self.assertRaises(UnterminatedLineError):
            list(iter_lines([b"a\nlast"], eof="error"))
        for policy in ("emit", "drop", "error"):
            self.assertEqual(list(iter_lines([b"a\r"], eof=policy)), ["a"])
            self.assertEqual(list(iter_lines([], eof=policy)), [])

    def test_lazy_backpressure_and_late_errors(self):
        pulled = []

        def source():
            pulled.append(1)
            yield b"a\nb\n"
            pulled.append(2)
            yield b"c\n" + b"x"*70000

        rows = iter_lines(source(), max_line_bytes=2)
        self.assertEqual(pulled, [])
        self.assertEqual((next(rows), next(rows)), ("a", "b"))
        self.assertEqual(pulled, [1])
        self.assertEqual(next(rows), "c")
        self.assertEqual(pulled, [1, 2])
        with self.assertRaises(LineLimitError):
            next(rows)

    def test_busy_and_abandoned_iterators(self):
        reader = LineReader()
        partial = reader.iter_feed(b"a\nb\n")
        self.assertEqual(next(partial), "a")
        with self.assertRaises(RuntimeError):
            reader.finish()
        with self.assertRaises(RuntimeError):
            reader.feed(b"more")
        partial.close()
        with self.assertRaises(RuntimeError):
            reader.feed(b"after abort")

    def test_async_backpressure(self):
        async def check():
            pulled = []

            async def source():
                pulled.append(1)
                yield b"first\r\nsecond\r"
                pulled.append(2)
                yield b"\nlast"

            rows = aiter_lines(source())
            self.assertEqual(await anext(rows), "first")
            self.assertEqual(await anext(rows), "second")
            self.assertEqual(pulled, [1])
            self.assertEqual([line async for line in rows], ["last"])
            self.assertEqual(pulled, [1, 2])

        asyncio.run(check())

    def test_json_literals_across_every_boundary(self):
        records = [True, False, None, -2, 1.25e-60, "line\n🍀雪\r", ["\u2028", {}], {"α": 3}]
        raw = "\r\n".join(json.dumps(x, ensure_ascii=False) for x in records).encode()
        self.assertEqual(list(iter_ndjson(one_byte(raw))), records)
        for i in range(len(raw)+1):
            self.assertEqual(list(iter_ndjson([raw[:i], raw[i:]])), records)
        self.assertEqual(list(iter_ndjson([b" \r\n0\n\t\rnull\n"])), [0, None])
        self.assertEqual(list(iter_ndjson([b"{}\ntruncated"], eof="drop")), [{}])

    def test_json_errors_reference_physical_lines(self):
        for bad in (b"NaN", b"+0", b"Infinity", b"1e9999", b"false true", b'{"key":'):
            rows = iter_ndjson([b"\r\n[]\r\n", bad])
            self.assertEqual(next(rows), [])
            with self.assertRaises(NDJSONError) as caught:
                next(rows)
            self.assertEqual(caught.exception.line_number, 3)
        with self.assertRaises(NDJSONError):
            list(iter_ndjson([b"\n"], skip_blank=False))

    def test_log_consumer_integration(self):
        feed = FeedConsumer()
        raw = '{"kind":"log","text":"雨"}\n{"kind":"metric","sensor":"a","value":5}'.encode()
        updates = [feed.accept_json(line) for line in iter_lines(one_byte(raw))]
        self.assertEqual([x.kind for x in updates], ["log", "metric"])
        self.assertEqual(feed.finish().metrics["a", ""].mean, 5)

    def test_reject_invalid_options(self):
        for options in ({"errors": "ignore"}, {"eof": "unknown"}, {"max_line_bytes": True},
                        {"max_line_bytes": -1}, {"max_line_bytes": 1.5}):
            with self.assertRaises(ValueError):
                LineReader(**options)
        with self.assertRaises(TypeError):
            LineReader(keep_empty=1)
        with self.assertRaises(TypeError):
            list(iter_lines(["already decoded"]))
        with self.assertRaises(TypeError):
            list(iter_ndjson([], skip_blank="sometimes"))


if __name__ == "__main__":
    unittest.main()
