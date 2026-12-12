"""Regression checks for retaining parsed logs and returning detached copies."""

import sys
import unittest
from unittest.mock import patch

if __package__:
    from . import consumer
else:
    import consumer


class LogSnapshotTests(unittest.TestCase):
    def test_one_decode_per_log_and_disjoint_snapshots(self):
        feed = consumer.FeedConsumer()
        raw = '{"text":"x","seq":3,"channel":"east","items":[{"v":[1.5,null,true]}]}'
        expected = [{"v": [1.5, None, True]}]
        decoder = consumer._DECODER
        with patch.object(decoder, "decode", wraps=decoder.decode) as decode:
            update = feed.accept_json(raw, "log")
            other = feed.accept_json(raw, "log")
            update.data["items"][0]["v"].clear()
            first = feed.finish()
            second = feed.finish()
            self.assertEqual(first.logs[0].data["items"], expected)
            first.logs[0].data["items"][0]["v"].append(2)
            self.assertEqual(first.logs[1].data["items"], expected)
            self.assertEqual(second.logs[0].data["items"], expected)
            second.logs[1].data["items"][0].clear()
            self.assertEqual(other.data["items"], expected)
            for log in feed.finish().logs:
                self.assertEqual((log.kind, log.channel, log.seq), ("log", "east", 3))
                self.assertNotIn("kind", log.data)
                self.assertEqual(log.data["items"], expected)
            self.assertEqual(decode.call_count, 2)

    def test_log_budget_uses_original_characters(self):
        compact = '{"text":"é"}'
        escaped = '{"text":"\\u00e9"} \r\n'
        feed = consumer.FeedConsumer(max_log_chars=len(compact) + len(escaped))
        for raw in (compact, escaped):
            feed.accept_json(raw, "log")
        self.assertEqual([log.data["text"] for log in feed.finish().logs], ["é", "é"])
        # After the oldest eviction, the last two still exceed the cap by one.
        feed.accept_json(compact + " ", "log")
        result = feed.finish()
        self.assertEqual((result.log_count, len(result.logs), result.dropped_logs), (3, 1, 2))

    @unittest.skipUnless(hasattr(sys, "set_int_max_str_digits"), "no integer digit limit")
    def test_accepted_log_survives_tighter_integer_limit(self):
        previous = sys.get_int_max_str_digits()
        limit = sys.int_info.str_digits_check_threshold
        raw = '{"text":"ok","n":1' + "0" * limit + "}"
        feed = consumer.FeedConsumer()
        try:
            sys.set_int_max_str_digits(limit + 1)
            feed.accept_json(raw, "log")
            sys.set_int_max_str_digits(limit)
            with self.assertRaises(consumer.FeedError):
                feed.accept_json(raw, "log")
            result = feed.finish()
        finally:
            sys.set_int_max_str_digits(previous)
        self.assertEqual(result.count, 1)
        self.assertEqual(result.logs[0].data["n"], 10 ** limit)

    def test_copy_preserves_supported_nesting(self):
        depth = 512
        raw = '{"text":"x","v":' + "[" * depth + "0" + "]" * depth + "}"
        try:
            consumer._DECODER.decode(raw)
        except RecursionError:
            self.skipTest("decoder cannot parse this nesting depth")

        def innermost(log):
            row = log.data["v"]
            for _ in range(depth - 1):
                row = row[0]
            return row

        feed = consumer.FeedConsumer()
        innermost(feed.accept_json(raw, "log")).append(1)
        first = feed.finish()
        self.assertEqual(innermost(first.logs[0]), [0])
        innermost(first.logs[0]).clear()
        self.assertEqual(innermost(feed.finish().logs[0]), [0])
