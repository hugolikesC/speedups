"""Generic SSE conformance and chunk-boundary tests. Run with unittest."""

from __future__ import annotations

import itertools
import random
import re
import sys
import unittest

if __package__:
    from .reference import ReferenceParser, parse_sse
    from .sse import SSEParser, aiter_events, iter_events
else:
    from reference import ReferenceParser, parse_sse
    from sse import SSEParser, aiter_events, iter_events


# A local test runner may replace this tuple with additional parser factories.
PARSERS = (ReferenceParser, SSEParser)
BOM = b"\xef\xbb\xbf"
ENDINGS = (b"\n", b"\r", b"\r\n")


def records(events):
    """Compare fields independently of dataclass or tuple representation."""
    return [(e.event, e.data, e.id, e.retry) for e in events]


def stream(parser, chunks):
    events = []
    for chunk in chunks:
        events.extend(parser.feed(chunk))
    events.extend(parser.finish())
    return records(events)


def blocks(raw, size):
    return (raw[i : i + size] for i in range(0, len(raw), size))


def partitions(raw):
    """All choices of cuts between consecutive bytes of a short record."""
    for mask in range(1 << (len(raw) - 1)):
        cuts = [0] + [i for i in range(1, len(raw)) if mask & (1 << (i - 1))] + [len(raw)]
        yield [raw[i:j] for i, j in zip(cuts, cuts[1:])]


class TestSSE(unittest.TestCase):
    def check_splits(self, raw, expected, *, errors="strict"):
        self.assertEqual(records(parse_sse(raw, errors=errors)), expected)
        for parser in PARSERS:
            self.assertEqual(stream(parser(errors=errors), blocks(raw, 1)), expected)
            for i in range(len(raw) + 1):
                chunks = (b"", raw[:i], b"", raw[i:], b"")
                actual = stream(parser(errors=errors), chunks)
                self.assertEqual(actual, expected, (parser, i, raw))

    def test_framing_and_eof(self):
        for raw in (b"", b"\n\r\n", BOM, b"data", b"data:x\n", b"data:x\r\n",
                    b"data:x\r", b":heartbeat\n\n", b"id:23\nevent:alert\n\n"):
            self.check_splits(raw, [])
        self.check_splits(b"data:one\n\ndata:two\ndata:pending", [("message", "one", "", None)])
        self.check_splits(b"data\n\n", [("message", "", "", None)])
        self.check_splits(b"data:\ndata\ndata:  x\ndata:\n\n", [("message", "\n\n x\n", "", None)])

    def test_line_endings(self):
        for first, second in itertools.product(ENDINGS, repeat=2):
            # Adjacent CR and LF form one delimiter.
            events = [] if (first, second) == (b"\r", b"\n") else [("message", "x", "", None)]
            self.check_splits(b"data:x" + first + second, events)

    def test_cr_dispatches_without_waiting_for_lf(self):
        for parser in PARSERS:
            p = parser()
            self.assertEqual(p.feed(b"data:x\r"), [])
            self.assertEqual(p.feed(b""), [])
            self.assertEqual(p.feed(b"\n"), [])
            self.assertEqual(records(p.feed(b"\r")), [("message", "x", "", None)])
            self.assertEqual(p.feed(b""), [])
            self.assertEqual(records(p.feed(b"\ndata:y\r\r")), [("message", "y", "", None)])
            self.assertEqual(p.finish(), [])

    def test_per_chunk_delivery(self):
        raw = BOM + (
            "id:雪\r\nevent:log\ndata: 🐟\n\n"
            "data: a\rdata: b\r\r\ndata:\n\ndata: pending"
        ).encode()
        complete = records(parse_sse(raw))
        for i in range(len(raw) + 1):
            # A prefix can end inside UTF-8. Its incomplete line cannot
            # contribute a dispatched event, even in replacement mode.
            prefix = records(parse_sse(raw[:i], errors="replace"))
            for parser in PARSERS:
                p = parser()
                self.assertEqual(records(p.feed(raw[:i])), prefix, (parser, i))
                self.assertEqual(records(p.feed(raw[i:])), complete[len(prefix):], (parser, i))
                self.assertEqual(p.finish(), [])

    def test_fields_and_persistence(self):
        raw = (
            b"id:node-7\r\nretry: 0012\r\nevent: discard\r\n\r\n"
            b"data: v:1\n:ignored\ndata:\tvalue\n\n"
            b"event: old\nevent: alarm\nid: bad\0id\nretry:+7\ndata: on\n\n"
            b"event:\nid\nretry:0\ndata\n\n"
        )
        self.check_splits(raw, [
            ("message", "v:1\n\tvalue", "node-7", 12),
            ("alarm", "on", "node-7", 12),
            ("message", "", "", 0),
        ])

    def test_exact_names_and_spaces(self):
        raw = (
            b"Data: no\n data: no\ndata : no\nid : no\nretry : 7\n: data: no\n"
            b"event:  log \ndata:  two  \ndata::tail\ndata:\x00\n\n"
            b"event: stale\nevent\ndata: done\n\n"
        )
        self.check_splits(raw, [
            (" log ", " two  \n:tail\n\x00", "", None),
            ("message", "done", "", None),
        ])

    def test_retry_ascii_and_significant_digits(self):
        bad = ("", " ", "-2", "+2", "  9", "7 ", "\t9", "9.0", "１２", "١٢", "²", "9" * 19 + "z")
        raw = ("retry:123\n" + "".join(f"retry:{value}\n" for value in bad) + "data:x\n\n").encode()
        self.check_splits(raw, [("message", "x", "", 123)])
        raw = b"retry:" + b"0" * 5000 + b"123456789012345678\ndata:ok\n\n"
        for parser in PARSERS:
            self.assertEqual(stream(parser(), blocks(raw, 47)), [("message", "ok", "", 123456789012345678)])
        too_many = b"retry: 0001234567890123456789\n\n"
        with self.assertRaises(ValueError):
            parse_sse(too_many)
        for parser in PARSERS:
            with self.assertRaises(ValueError):
                stream(parser(), blocks(too_many, 1))

    def test_only_one_leading_bom(self):
        self.check_splits(BOM + b"data: yes\r\r", [("message", "yes", "", None)])
        raw = BOM + BOM + b"data: no\n\ndata:" + BOM + b"x\n\n" + BOM + b"data:no\n\n"
        self.check_splits(raw, [("message", "\ufeffx", "", None)])

    def test_unicode_is_not_a_line_break(self):
        text = "🌧 café 松\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"
        raw = f"id: 雪\revent: météo\ndata: {text}\r\n\r\n".encode()
        self.check_splits(raw, [("météo", text, "雪", None)])

    def test_all_short_partitions(self):
        for raw, text in ((b"data\r\r", ""), (BOM + b"data\n\n", ""), ("data:¢\r\n\r\n".encode(), "¢")):
            expected = [("message", text, "", None)]
            for chunks in partitions(raw):
                for parser in PARSERS:
                    self.assertEqual(stream(parser(), chunks), expected, (parser, chunks))

    def test_malformed_utf8(self):
        bad = (
            b"\xef", b"\xef\xbb", b":\xff\n\n", b"ignored:\xc0\xaf\n",
            b"data: \xed\xa0\x80\n\n", b"data:\xf4\x90\x80\x80\r\r",
            b"data:x\r\n\r\nid:\xe2\x82", b"data:\xe2\x82\n\n", b"data:\xf0(\x8c(\n\n",
        )
        for raw in bad:
            with self.assertRaises(UnicodeDecodeError):
                parse_sse(raw)
            for parser in PARSERS:
                for i in range(len(raw) + 1):
                    p = parser()
                    with self.assertRaises(UnicodeDecodeError, msg=(parser, i, raw)):
                        stream(p, (raw[:i], raw[i:]))
                    with self.assertRaises(RuntimeError):
                        p.feed(b"data:after failure\n\n")
            self.check_splits(raw, records(parse_sse(raw, errors="replace")), errors="replace")
        self.check_splits(
            b"id:\xff\ndata:\xf0\x9f\r\r",
            [("message", "\ufffd", "\ufffd", None)],
            errors="replace",
        )

    def test_successful_close(self):
        for parser in PARSERS:
            p = parser()
            self.assertEqual(p.feed(b"data:incomplete"), [])
            self.assertEqual(p.finish(), [])
            self.assertEqual(p.finish(), [])
            with self.assertRaises(RuntimeError):
                p.feed(b"data:late\n\n")

    def test_randomized_differential(self):
        rng = random.Random(716)
        lines = [
            "", "", ":", ": ping", "unknown", "id", "id: café", "id: bad\0id",
            "retry: 30", "retry: 0", "retry:-1", "event", "event: log",
            "data", "data: α", "data:  telemetry:🌡", "data: x\u2028y",
        ]
        raw = BOM + b"".join(rng.choice(lines).encode() + rng.choice(ENDINGS) for _ in range(600))
        expected = records(parse_sse(raw))
        self.assertGreater(len(expected), 20)
        for size in (1, 2, 3, 7, 31, 127, 1024, len(raw)):
            for parser in PARSERS:
                self.assertEqual(stream(parser(), blocks(raw, size)), expected, (parser, size))

    def test_long_fragmented_line(self):
        message = "go:🌳" * 8192
        raw = f"data: {message}\r\n\r\n".encode()
        for parser in PARSERS:
            self.assertEqual(stream(parser(), blocks(raw, 113)), [("message", message, "", None)])

    def test_utf8_cannot_span_a_line_ending(self):
        for end in ENDINGS:
            raw = b"data:\xc2" + end + b"data:\xa2" + end + end
            self.check_splits(raw, [("message", "\ufffd\n\ufffd", "", None)], errors="replace")
            for parser in PARSERS:
                with self.assertRaises(UnicodeDecodeError):
                    stream(parser(), blocks(raw, 1))

    def test_mixed_valid_and_malformed_streams(self):
        rng = random.Random(15037)
        fields = (b"event: ", b"data", b"data:", b"data: ", b"ignored:", b":", b"id:", b"retry:", b"")
        values = (b"", b":", b"a", b"0123", b"\0", BOM, "é🍀".encode(), b"\xe2\x82", b"\xff", b"\x80")
        endings = ENDINGS + (b"\n\n", b"\r\r", b"\r\n\r\n", b"")
        for k in range(256):
            raw = (BOM if k % 4 == 0 else b"") + b"".join(
                rng.choice(fields) + rng.choice(values) + rng.choice(endings)
                for _ in range(rng.randrange(1, 15))
            )
            chunks = []
            at = 0
            while at < len(raw):
                size = rng.randrange(1, 20)
                chunks.append(raw[at:at + size])
                at += size
            for errors in ("strict", "replace"):
                try:
                    expected = records(parse_sse(raw, errors=errors))
                except UnicodeDecodeError:
                    for parser in PARSERS:
                        with self.assertRaises(UnicodeDecodeError, msg=(parser, k)):
                            stream(parser(errors=errors), chunks)
                else:
                    for parser in PARSERS:
                        self.assertEqual(stream(parser(errors=errors), chunks), expected, (parser, k))


class TestBatchSpans(unittest.TestCase):
    """Compare each delivery and the complete wire result independently."""

    def compare(self, *chunks, errors="strict"):
        oracle = ReferenceParser(errors=errors)
        deliveries = [records(oracle.feed(part)) for part in chunks]
        self.assertEqual(oracle.finish(), [])
        expected = records(parse_sse(b"".join(chunks), errors=errors))
        self.assertEqual(list(itertools.chain.from_iterable(deliveries)), expected)
        for parser in PARSERS:
            p = parser(errors=errors)
            for i, part in enumerate(chunks):
                self.assertEqual(records(p.feed(part)), deliveries[i], (parser, i, len(part)))
            self.assertEqual(p.finish(), [])

    def test_common_shapes_and_sticky_metadata(self):
        shapes = ("data", "compact", "event data", "id data", "id event data", "event id data")
        for shape, end in itertools.product(shapes, (b"\n", b"\r\n")):
            frames = []
            for i in range(96):
                fields = {
                    "data": f"data:  reading:{i}",
                    "compact": f"data:reading:{i}",
                    "event": f"event: log-{i % 4}" if i % 7 else "event:",
                    "id": f"id: 台:{i}" if i % 11 else "id:",
                }
                lines = [fields[k].encode() for k in shape.split()]
                frames.append(end.join(lines) + end + end)
            batch = b"".join(frames)
            self.assertGreaterEqual(len(batch), 1024)
            with self.subTest(shape=shape, end=end):
                self.compare(batch)
                self.compare(BOM[:2], BOM[2:] + b"id:seed\nretry:42\n\n", batch, b"data:after\n\n")

    def test_exact_batch_edges(self):
        prefix = b"data: first\n\ndata: "
        suffix = b"\n\ndata: last\n\n"
        for size in (1023, 1024, 1025, 262143, 262144, 262145):
            self.compare(prefix + b"x" * (size - len(prefix) - len(suffix)) + suffix)

    def test_spanning_pending_prefix_and_utf8_suffix(self):
        for size in (1023, 1024, 1025, 4096):
            start = b"tial\n\nid:42\ndata: "
            stop = b"\n\nid:final\ndata: \xe2"
            middle = start + b"x" * (size - len(start) - len(stop)) + stop
            self.compare(b"id:before\nretry:5\ndata:par", middle, b"\x82", b"\xac\n\n")
        body = b"event:log\ndata:ok\r\n\r\n" * 80
        self.compare(b"data:previous\r", b"\n\r\n" + body + b"data:last\r", b"\n\r\n")

    def test_irregular_field_in_middle_of_batch(self):
        run = b"data: reading\n\n" * 48
        for middle in (b"data:a\ndata:b\n\n", b"id:no\0id\ndata:x\n\n",
                       b"Data:ignored\ndata\n\n", b":tick\nretry:7\n\n", b"data:x\r\r",
                       b"event:x\nevent:y\ndata:z\n\n", b"data: embedded\0text\n\n"):
            self.compare(run + middle + run, b"data:after\n\n")

    def test_bad_utf8_in_batch_and_split_suffix(self):
        run = b"event:log\ndata:ok\n\n" * 64
        for chunks in ((run + b"ignored:\xff\n\n" + run,),
                       (run + b"event:\xff\ndata:x\n\n" + run,),
                       (run + b"data:\xc2", b"\n\n" + run)):
            self.compare(*chunks, errors="replace")
            for parser in PARSERS:
                with self.assertRaises(UnicodeDecodeError):
                    stream(parser(), chunks)


def production():
    return (parser for parser in PARSERS if parser is not ReferenceParser)


class TestProductionLimits(unittest.TestCase):
    def check_limit(self, raw, name, exact, *, errors="strict"):
        expected = records(parse_sse(raw, errors=errors))
        for parser in production():
            for size in (1, 3, len(raw)):
                good = parser(errors=errors, **{name: exact})
                self.assertEqual(stream(good, blocks(raw, size)), expected)
                rejected = parser(errors=errors, **{name: exact - 1})
                with self.assertRaises(ValueError, msg=(name, size)):
                    stream(rejected, blocks(raw, size))
                with self.assertRaises(RuntimeError):
                    rejected.feed(b"")

    def test_line_bytes_exclude_bom_and_terminators(self):
        self.check_limit(BOM + "data:é\r\n\r\n".encode(), "max_line_bytes", 7)
        self.check_limit(b"data:\xff\n\n", "max_line_bytes", 6, errors="replace")

    def test_event_bytes_include_comments_unknown_and_control(self):
        body = [b":abc", b"extra:0", b"id:a", b"retry:5", b"event:t", b"data:x"]
        raw = BOM + b"\r\n".join(body) + b"\r\n\r\n" + b"data:next\n\n"
        self.check_limit(raw, "max_event_bytes", sum(map(len, body)))
        self.check_limit(b":abc\r\r:abc\r\rdata\r\r", "max_event_bytes", 4)

    def test_empty_data_counts_as_one_line(self):
        self.check_limit(b"data\r:ping\rdata:\r\rdata:x\r\r", "max_data_lines", 2)

    def test_positive_integer_limits(self):
        for parser in production():
            for name in ("max_line_bytes", "max_event_bytes", "max_data_lines"):
                for value in (0, -1, 1.5, True):
                    with self.assertRaises((TypeError, ValueError), msg=(name, value)):
                        parser(**{name: value})

    def test_eager_bounds_on_partial_first_line(self):
        for parser in production():
            for name in ("max_line_bytes", "max_event_bytes"):
                for pieces in ((b"xyz",), (b"\xef", b"\xbb", b"\xbfxy", b"z")):
                    p = parser(**{name: 3})
                    for piece in pieces:
                        self.assertEqual(p.feed(piece), [])
                    with self.assertRaises(ValueError):
                        p.feed(b"!")
                    with self.assertRaises(RuntimeError):
                        p.finish()
                # The second byte rules out the optional BOM.
                p = parser(**{name: 1})
                self.assertEqual(p.feed(b"\xef"), [])
                with self.assertRaises(ValueError):
                    p.feed(b"\xbc")

    def test_eager_total_across_partial_lines(self):
        for parser in production():
            p = parser(max_event_bytes=6)
            self.assertEqual(p.feed(b":abc\r\nxy"), [])
            with self.assertRaises(ValueError):
                p.feed(b"z")

    def test_wire_accounting_matrix(self):
        rng = random.Random(7609)
        bodies = (b":", b"", b"extra:0", b"data:", b"event:log", b"data", b"data:\xff",
                  b"id:x", b"data:\xc3\xa9", b"data:\xc2", BOM + b"data:x")
        endings = ENDINGS + (b"\n\n", b"\r\r", b"\r\n\r\n")
        for sample in range(128):
            raw = (BOM if sample % 3 == 0 else b"") + b"".join(
                rng.choice(bodies) + rng.choice(endings) for _ in range(rng.randrange(1, 14))
            ) + rng.choice((b"", b"partial", BOM[:2]))
            line, event, count = rng.randrange(1, 12), rng.randrange(2, 24), rng.randrange(1, 5)
            # Count directly on wire bytes before Unicode replacement.
            lines = re.split(rb"\r\n|\r|\n", raw.removeprefix(BOM))
            size = data = 0
            exceeded = False
            for i, field in enumerate(lines):
                if not field:
                    size = data = 0
                    continue
                size += len(field)
                if i < len(lines) - 1 and field.partition(b":")[0] == b"data":
                    data += 1
                if len(field) > line or size > event or data > count:
                    exceeded = True
                    break
            expected = records(parse_sse(raw, errors="replace"))
            for width in (1, rng.randrange(1, 45), len(raw)):
                for parser in production():
                    p = parser(errors="replace", max_line_bytes=line,
                               max_event_bytes=event, max_data_lines=count)
                    if exceeded:
                        with self.assertRaises(ValueError, msg=(parser, sample, width)):
                            stream(p, blocks(raw, width))
                    else:
                        self.assertEqual(stream(p, blocks(raw, width)), expected, (parser, sample))

    def test_large_positive_limits(self):
        raw = b"data:x\n\nevent:log\ndata:y\n\ndata:z\n\n"
        for parser in production():
            for n in (sys.maxsize, 1 << 100):
                p = parser(max_line_bytes=n, max_event_bytes=n, max_data_lines=n)
                self.assertEqual(stream(p, [raw]), records(parse_sse(raw)))


class TestLifecycle(unittest.TestCase):
    def test_invalid_options_and_nonbytes(self):
        for parser in PARSERS:
            with self.assertRaises(ValueError):
                parser(errors="ignore")
        for parser in production():
            for value in ("data:text\n\n", None, 3, bytearray(b"x"), memoryview(b"x")):
                p = parser()
                with self.assertRaises(TypeError):
                    p.feed(value)
                self.assertEqual(records(p.feed(b"data:x\n\n")), [("message", "x", "", None)])

    def test_metadata_updates_without_dispatch(self):
        for parser in production():
            p = parser()
            self.assertEqual((p.last_event_id, p.retry), ("", None))
            self.assertEqual(p.feed(b"id:zone-1\nretry:12\n\nid:bad\0id\nretry:+11\n"), [])
            self.assertEqual((p.last_event_id, p.retry), ("zone-1", 12))
            self.assertEqual(p.feed(b"id\nretry:0\r"), [])
            self.assertEqual((p.last_event_id, p.retry), ("", 0))

    def test_lazy_first_valid_then_invalid(self):
        for parser in production():
            for broken in (b"data:\xff\n\n", b"event:\xff\ndata:y\n\n", b":\xff\n\n"):
                p = parser()
                events = p.iter_feed(b"data:valid\n\n" + broken)
                self.assertEqual(next(events).data, "valid")
                with self.assertRaises(UnicodeDecodeError):
                    next(events)
                with self.assertRaises(RuntimeError):
                    p.finish()
                with self.assertRaises(RuntimeError):
                    p.feed(b"")

    def test_busy_until_iterator_exhausted(self):
        for parser in production():
            p = parser()
            active = p.iter_feed(b"data:a\n\ndata:b\n\n")
            self.assertEqual(next(active).data, "a")
            with self.assertRaises(RuntimeError):
                p.feed(b"")
            with self.assertRaises(RuntimeError):
                p.finish()
            with self.assertRaises(RuntimeError):
                next(p.iter_feed(b"data:out of order\n\n"))
            self.assertEqual([e.data for e in active], ["b"])
            self.assertEqual(p.feed(b":ping\n"), [])
            self.assertEqual(p.finish(), [])
            with self.assertRaises(RuntimeError):
                list(p.iter_feed(b""))

    def test_abandoned_iteration_fails_closed(self):
        for parser in production():
            p = parser()
            it = p.iter_feed(b"data:first\r\rdata:second\r\r")
            self.assertEqual(next(it).data, "first")
            it.close()
            with self.assertRaises(RuntimeError):
                p.feed(b"data:late\n\n")
            with self.assertRaises(RuntimeError):
                p.finish()

    def test_sync_source_backpressure(self):
        pulled = []

        def chunks():
            pulled.append(1)
            yield b"data:1\n\ndata:2\n\n"
            pulled.append(2)
            yield b"data:3\n\n"

        it = iter_events(chunks())
        self.assertEqual(pulled, [])
        self.assertEqual(next(it).data, "1")
        self.assertEqual(next(it).data, "2")
        self.assertEqual(pulled, [1])
        self.assertEqual(next(it).data, "3")
        self.assertEqual(pulled, [1, 2])
        self.assertEqual(list(it), [])


class TestAsyncSource(unittest.IsolatedAsyncioTestCase):
    async def test_no_prefetch_or_read_after_cancel(self):
        pulled = []

        async def chunks():
            pulled.append(1)
            yield b"data:1\n\ndata:2\n\n"
            pulled.append(2)
            yield b"data:3\n\n"
            pulled.append(3)
            yield b"data:4\n\n"

        it = aiter_events(chunks())
        self.assertEqual(pulled, [])
        self.assertEqual((await anext(it)).data, "1")
        self.assertEqual((await anext(it)).data, "2")
        self.assertEqual(pulled, [1])
        self.assertEqual((await anext(it)).data, "3")
        await it.aclose()
        self.assertEqual(pulled, [1, 2])

    async def test_incremental_decode_and_final_validation(self):
        async def chunks():
            for part in (BOM[:1], BOM[1:] + b"data:\xc2", b"\xa2\r", b"\r", b"data:\xe2"):
                yield part

        it = aiter_events(chunks())
        self.assertEqual((await anext(it)).data, "¢")
        with self.assertRaises(UnicodeDecodeError):
            await anext(it)
        self.assertEqual([e.data async for e in aiter_events(chunks(), errors="replace")], ["¢"])


if __name__ == "__main__":
    unittest.main()
