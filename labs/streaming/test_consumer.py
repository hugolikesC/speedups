"""Run locally with python3 -B -m unittest -v test_consumer."""

import json
import unittest
from collections import Counter, defaultdict
from types import SimpleNamespace

if __package__:
    from .consumer import FeedConsumer, FeedError, Metric
    from .fixtures import mixed_records, mixed_stream
    from .reference import parse_sse
    from .sse import iter_events
else:
    from consumer import FeedConsumer, FeedError, Metric
    from fixtures import mixed_records, mixed_stream
    from reference import parse_sse
    from sse import iter_events


class ConsumerTests(unittest.TestCase):
    def test_named_and_data_only(self):
        feed = FeedConsumer()
        log = feed.accept(SimpleNamespace(event="log", data='{"seq":4,"text":"東京"}'))
        self.assertEqual((log.kind, log.seq, log.channel, log.data["text"]), ("log", 4, "log", "東京"))
        raw = '{"kind":"notice","seq":2,"channel":"east","body":[1,2]}'
        note = feed.accept(SimpleNamespace(event="message", data=raw))
        self.assertEqual((note.kind, note.seq, note.channel), ("notice", 2, "east"))
        self.assertEqual(note.data, json.loads(raw))
        obj = feed.accept_json('{"heartbeat":true}\n')
        self.assertEqual((obj.kind, obj.seq, obj.channel), ("message", None, "message"))
        self.assertEqual(feed.finish().channels, {"log": 1, "east": 1, "message": 1})

    def test_metrics_by_sensor_and_unit(self):
        feed = FeedConsumer()
        for value in (-3, 9, 0):
            feed.accept_json(json.dumps({"sensor": "a", "value": value, "unit": "ms"}), "metric")
        feed.accept_json('{"kind":"metric","sensor":"a","value":1.5,"channel":"b"}')
        feed.accept_json('{"kind":"metric","sensor":"b","unit":"ms","value":2}')
        summary = feed.finish()
        self.assertEqual(summary.metrics["a", "ms"], Metric(3, 6, -3, 9))
        self.assertEqual(summary.metrics["a", "ms"].mean, 2)
        self.assertEqual(summary.metrics["a", ""].mean, 1.5)
        self.assertEqual(summary.metrics["b", "ms"].total, 2)
        self.assertEqual(summary.channels, {"a": 3, "b": 2})
        self.assertEqual((summary.count, summary.log_count), (5, 0))

    def test_cancellation_and_exact_integer(self):
        feed = FeedConsumer()
        for value in (1e20, 1.0, -1e20):
            feed.accept_json(json.dumps({"sensor": "f", "value": value}), "metric")
        for value in (2**60, 1, -(2**60)):
            feed.accept_json(json.dumps({"sensor": "i", "value": value}), "metric")
        metrics = feed.finish().metrics
        self.assertEqual(metrics["f", ""].total, 1.0)
        self.assertEqual(metrics["i", ""].total, 1)
        self.assertIsInstance(metrics["i", ""].total, int)

    def test_mixed_integer_and_float_precision(self):
        for values in ((2**53+1, -float(2**53)), (-float(2**53), 2**53+1),
                       (0.5, 1e100, 0.25, -1e100, 0.25)):
            feed = FeedConsumer()
            for value in values:
                feed.accept_json(json.dumps({"sensor": "mix", "value": value}), "metric")
            self.assertEqual(feed.finish().metrics["mix", ""].total, 1.0)

    def test_detached_log_snapshots(self):
        feed = FeedConsumer(max_logs=2)
        update = feed.accept_json('{"kind":"log","text":"one","details":[1]}')
        update.data["details"].append(2)
        first = feed.finish()
        self.assertEqual(first.logs[0].data["details"], [1])
        first.channels.clear()
        first.logs[0].data.clear()
        self.assertEqual(feed.finish().logs[0].data["text"], "one")
        feed.accept_json('{"text":"two"}', "log")
        feed.accept_json('{"text":"three"}', "log")
        result = feed.finish()
        self.assertEqual([x.data["text"] for x in result.logs], ["two", "three"])
        self.assertEqual((first.count, result.log_count, result.dropped_logs), (1, 3, 1))
        self.assertEqual(result.channels, {"log": 3})

    def test_log_character_limit(self):
        raw = '{"text":"🍀"}'
        feed = FeedConsumer(max_log_chars=len(raw) * 2)
        for _ in range(3):
            feed.accept_json(raw, "log")
        self.assertEqual(len(feed.finish().logs), 2)
        feed.accept_json(json.dumps({"text": "x"*100}), "log")
        self.assertEqual(feed.finish().logs, ())
        feed.accept_json(raw, "log")
        self.assertEqual(feed.finish().dropped_logs, 4)
        for limits in ({"max_logs": 0}, {"max_log_chars": 0}):
            disabled = FeedConsumer(**limits)
            self.assertEqual(disabled.accept_json(raw, "log").data["text"], "🍀")
            self.assertEqual(disabled.finish().dropped_logs, 1)

    def test_invalid_records_are_atomic(self):
        feed = FeedConsumer()
        feed.accept_json('{"sensor":"x","value":1e308}', "metric")
        before = feed.finish()
        invalid = [
            ("", "[]"), ("", "{} {}"), ("", "{"), ("", "null"), ("", b"{}"),
            ("", '{"a":{"x":1,"x":1}}'), ("", '{"kind":"a","kind":"a"}'),
            ("", '{"kind":null}'), ("", '{"kind":""}'), ("", '{"channel":1}'),
            ("", '{"seq":true}'), ("", '{"seq":null}'), ("", '{"seq":-1}'),
            ("metric", '{"kind":"log","text":"bad"}'), ("log", '{"text":false}'),
            ("log", '{}'), ("metric", '{"value":1}'), ("metric", '{"sensor":"x"}'),
            ("metric", '{"sensor":"x","value":true}'), ("metric", '{"sensor":"x","value":"3"}'),
            ("metric", '{"sensor":"x","value":1e308}'), ("metric", '{"sensor":"x","value":1,"unit":1}'),
            ("", '{"value":NaN}'), ("", '{"value":Infinity}'), ("", '{"value":1e500}'),
            ("", json.dumps({"channel": "x"*257})), ("x"*257, '{}'),
        ]
        for kind, raw in invalid:
            with self.subTest(event=kind, data=raw), self.assertRaises(FeedError):
                feed.accept_json(raw, kind)
            self.assertEqual(feed.finish(), before)
        feed.accept_json('{"sensor":"x","value":-1e308}', "metric")
        self.assertEqual(feed.finish().metrics["x", ""].total, 0.0)

    def test_limits_allow_existing_series(self):
        feed = FeedConsumer(max_channels=1, max_metrics=1)
        feed.accept_json('{"sensor":"a","value":1}', "metric")
        with self.assertRaises(FeedError):
            feed.accept_json('{"sensor":"b","value":2}', "metric")
        with self.assertRaises(FeedError):
            feed.accept_json('{"sensor":"a","unit":"s","value":2}', "metric")
        feed.accept_json('{"sensor":"a","value":3}', "metric")
        self.assertEqual(feed.finish().metrics, {("a", ""): Metric(2, 4, 1, 3)})
        self.assertEqual(feed.finish().count, 2)
        tiny = FeedConsumer(max_record_chars=2)
        tiny.accept_json("{}")
        with self.assertRaises(FeedError):
            tiny.accept_json("{} ")
        for limit in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                FeedConsumer(max_logs=limit)

    def test_live_delivery_before_eof(self):
        feed = FeedConsumer(max_logs=1)
        first = '{"seq":0, "text":"café"}'.encode()
        tail = '{"seq":1, "sensor":"clock", "value":7}'.encode()

        def source():
            for byte in b"event: log\r\ndata: " + first + b"\r\n\r\n":
                yield bytes([byte])
            self.assertEqual(feed.finish().count, 1)
            yield b"event: metric\ndata: " + tail + b"\n\n"

        iterator = iter_events(source())
        self.assertEqual(feed.accept(next(iterator)).data["text"], "café")
        self.assertEqual(feed.accept(next(iterator)).seq, 1)
        self.assertEqual(list(iterator), [])
        self.assertEqual(feed.finish().metrics["clock", ""].total, 7)

    def test_long_feed_keeps_only_log_suffix(self):
        feed = FeedConsumer(max_logs=3)
        for i in range(5000):
            feed.accept_json('{"text":"sample", "seq":%d}' % i, "log")
        summary = feed.finish()
        self.assertEqual(summary.dropped_logs, 4997)
        self.assertEqual([record.seq for record in summary.logs], [4997, 4998, 4999])

    def test_mixed_sse_fixtures(self):
        expected = list(mixed_records(300))
        by_key = defaultdict(list)
        channels = Counter()
        for record in expected:
            channels[record.get("sensor", record["kind"])] += 1
            if record["kind"] == "metric":
                by_key[record["sensor"], record["unit"]].append(record["value"])
        for named in (True, False):
            for eol in (b"\r\n", b"\r", b"\n"):
                feed = FeedConsumer(max_logs=7)
                frames = parse_sse(mixed_stream(300, eol=eol, named=named))
                self.assertEqual([feed.accept(f).data for f in frames], expected)
                summary = feed.finish()
                self.assertEqual(summary.channels, channels)
                self.assertEqual((summary.count, summary.log_count, len(summary.logs)), (300, 100, 7))
                self.assertEqual([r.seq for r in summary.logs], list(range(279, 300, 3)))
                for key, values in by_key.items():
                    self.assertEqual(summary.metrics[key], Metric(len(values), sum(values), min(values), max(values)))


if __name__ == "__main__":
    unittest.main()
