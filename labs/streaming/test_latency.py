"""Fixture fidelity and schedule causality. No timing thresholds."""

import json
import unittest

if __package__:
    from . import fixtures as fx
    from .consumer import FeedConsumer
    from .latency import benchmark
    from .sse import SSEParser
else:
    import fixtures as fx
    from consumer import FeedConsumer
    from latency import benchmark
    from sse import SSEParser


class Fixtures(unittest.TestCase):
    def test_round_trip(self):
        sources = ((fx.log_records, fx.text_stream),
                   (fx.metric_records, fx.metrics_stream),
                   (fx.mixed_records, fx.mixed_stream))
        for records, stream in sources:
            expected = tuple(records(25))
            self.assertEqual(tuple(r["seq"] for r in expected), tuple(range(25)))
            for eol in (b"\n", b"\r", b"\r\n"):
                for named in (True, False):
                    wire = stream(25, eol=eol, named=named)
                    for parts in (fx.chunks(wire, 1), fx.chunks(wire, 4096),
                                  fx.random_chunks(wire, seed=17, maximum=13)):
                        with self.subTest(source=stream.__name__, eol=eol, named=named):
                            parser, consumer = SSEParser(), FeedConsumer()
                            events = [e for part in parts for e in parser.feed(part)]
                            self.assertEqual(parser.finish(), [])
                            kinds = [r["kind"] if named else "message" for r in expected]
                            self.assertEqual([e.event for e in events], kinds)
                            self.assertEqual(tuple(consumer.accept(e).data for e in events),
                                             expected)
                            self.assertEqual(consumer.finish().count, len(expected))
        self.assertEqual(fx.text_parts(25), tuple(r["text"] for r in fx.log_records(25)))

    def test_chunk_boundaries(self):
        raw = fx.mixed_stream(5)
        parts = tuple(fx.random_chunks(raw, 8, 11))
        self.assertEqual(parts, tuple(fx.random_chunks(raw, 8, 11)))
        self.assertTrue(all(1 <= len(part) <= 11 for part in parts))
        self.assertEqual(b"".join(parts), raw)
        self.assertEqual(list(fx.scheduled_chunks([])), [])
        packets = fx.scheduled_chunks([b"ab", b"cde", b"f", b"gh", b"ijk"],
                                      interval_ns=7, batch_size=2, chunk_size=3)
        self.assertEqual(list(packets), [(7, b"abc"), (7, b"de"), (21, b"fgh"),
                                         (28, b"ijk")])

    def test_invalid_arguments(self):
        for parts in (fx.metric_records(-1), fx.frames([], eol=b" "),
                      fx.chunks(b"", 0), fx.random_chunks(b"", maximum=-1),
                      fx.scheduled_chunks([], interval_ns=-1),
                      fx.scheduled_chunks([], batch_size=0),
                      fx.scheduled_chunks([], chunk_size=0)):
            with self.assertRaises(ValueError):
                list(parts)


class Latency(unittest.TestCase):
    def test_window_and_release_bounds(self):
        # Single event, simultaneous arrivals, split UTF-8, short final batch,
        # one batch covering the whole feed, and multiple frames per packet.
        settings = ((1, 1, 0, 1, 1), (9, 7, 0, 3, 1), (17, 5, 1, 4, 17),
                    (16, 8, 1000, 99, 512), (21, 17, 1000, 8, 1), (21, 13, 1000, 8, 2048))
        for count, window, gap, batch, chunk in settings:
            for named in (True, False):
                with self.subTest(count=count, window=window, named=named):
                    report = benchmark(count, window, gap, batch, chunk, 1, named)
                    json.dumps(report, allow_nan=False)
                    cases = report["cases"]
                    self.assertEqual(set(cases), {"available", "paced", "needs_all"})
                    for name, case in cases.items():
                        n = count if name == "needs_all" else window
                        samples = [r["value"] for r in fx.metric_records(n)]
                        self.assertEqual(case["mean_ms"], sum(samples) / n)
                        self.assertEqual(case["window"], n)
                        delays = [min(start + batch, count) - 1
                                  for start in range(0, count, batch)]
                        step = 0 if name == "available" else gap
                        first = next(i for i in delays if i + 1 >= n) * step / 1000
                        end = (count - 1) * step / 1000
                        self.assertEqual(case["window_release_ms"], first)
                        self.assertEqual(case["final_release_ms"], end)
                        self.assertEqual(set(case["methods"]),
                                         {"stream_sse", "stream_reference", "stream_lf",
                                          "buffered_lf", "buffered_sse"})
                        for method, row in case["methods"].items():
                            floor = end if method.startswith("buffered_") else first
                            self.assertGreaterEqual(row["first_ms"], floor)
                            self.assertGreaterEqual(row["completion_ms"],
                                                    max(end, row["first_ms"], row["service_ms"]))

    def test_invalid_arguments(self):
        for kwargs in (dict(count=0), dict(window=0), dict(window=129),
                       dict(interval_us=-1), dict(batch_size=0),
                       dict(chunk_size=0), dict(repeats=0)):
            with self.assertRaises(ValueError):
                benchmark(**kwargs)


if __name__ == "__main__":
    unittest.main()
