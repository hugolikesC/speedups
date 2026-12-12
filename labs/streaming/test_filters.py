"""Selection must commute with dispatch, even across mixed feed boundaries."""

from __future__ import annotations

import asyncio
import unittest

if __package__:
    from .fixtures import chunks, random_chunks
    from .reference import parse_sse
    from .sse import SSEEvent, SSELimitError, SSEParser, iter_events
else:
    from fixtures import chunks, random_chunks
    from reference import parse_sse
    from sse import SSEEvent, SSELimitError, SSEParser, iter_events

BACKENDS = (SSEParser,)


def _events(parser, parts, mode):
    result = []
    for i, block in enumerate(parts):
        lazy = mode == "lazy" or (mode == "alternating" and i % 2)
        result.extend(parser.iter_feed(block) if lazy else parser.feed(block))
    result.extend(parser.finish())
    return result


class TestSelection(unittest.TestCase):
    def test_exact_names_default_and_last_field(self):
        raw = ("event: a\ndata: skip\n\n"
               "event: b\ndata: skip too\n\n"
               "event: a\ndata: seen\nevent: ab\n\n"
               "data: default\nevent:\n\n"
               "event: 運用\ndata: 測定\n\n").encode()
        for factory in BACKENDS:
            for names in ("ab", (), None, {"message", "運用"}):
                filt = {names} if isinstance(names, str) else names
                want = [e for e in parse_sse(raw) if filt is None or e.event in filt]
                for size in (1, 7, 4096):
                    got = _events(factory(events=names), chunks(raw, size), "alternating")
                    self.assertEqual(got, want)
            with self.assertRaises(TypeError):
                factory(events=["sample", 7])
        self.assertEqual(list(iter_events([raw], events="ab")),
                         [SSEEvent("ab", "seen")])

    def test_backend_selection_in_iterators(self):
        if __package__:
            from .sse import aiter_events
        else:
            from sse import aiter_events
        raw = b"event: other\ndata: x\n\nevent: log\ndata: yes\n\n"
        want = [SSEEvent("log", "yes")]

        async def incoming():
            for block in chunks(raw, 3):
                yield block

        async def replay(factory):
            return [e async for e in aiter_events(incoming(), parser_type=factory, events="log")]

        for factory in BACKENDS:
            self.assertEqual(list(iter_events(chunks(raw, 4), parser_type=factory, events="log")), want)
            self.assertEqual(asyncio.run(replay(factory)), want)

    def test_sticky_updates_even_when_unselected(self):
        raw = (b"id: 007\nretry: 125\nevent: off\ndata: skipped\n\n"
               b"event: on\ndata: a\ndata: b\n\n"
               b"id: last\nevent: off\ndata: hidden\n\n")
        for factory in BACKENDS:
            for i in range(len(raw)+1):
                p = factory(events=("on",))
                got = _events(p, (raw[:i], raw[i:]), "alternating")
                self.assertEqual(got, [SSEEvent("on", "a\nb", "007", 125)])
                self.assertEqual((p.last_event_id, p.retry), ("last", 125))

    def test_selected_events_inside_batches(self):
        for eol in (b"\n", b"\r\n"):
            raw = b"".join(
                f"id: {i}\nevent: {'keep' if i%7 == 0 else 'other'}\ndata:測定{i}\n\n".encode()
                for i in range(180)
            ).replace(b"\n", eol)
            want = [r for r in parse_sse(raw) if r.event == "keep"]
            for factory in BACKENDS:
                for mode in ("batch", "lazy", "alternating"):
                    for parts in ([raw], chunks(raw, 2048), random_chunks(raw, 91)):
                        parser = factory(events={"keep"})
                        self.assertEqual(_events(parser, parts, mode), want)
                        self.assertEqual(parser.last_event_id, "179")

    def test_skipped_batch_keeps_last_id_in_each_field_order(self):
        # Work through full, homogeneous blocks eligible for the batch scanner.
        for template in (
            "event: hidden\nid: {i}\ndata: value\n\n",
            "id: {i}\nevent: hidden\ndata: value\n\n",
            "id: {i}\ndata: value\n\n",
            "data: value {i}\n\n",
        ):
            for eol in (b"\n", b"\r\n"):
                raw = "".join(template.format(i=i) for i in range(150)).encode()
                raw = raw.replace(b"\n", eol)
                self.assertGreater(len(raw), 1024)
                expected_id = "149" if "id:" in template else "before"
                for factory in BACKENDS:
                    p = factory(events="keep")
                    self.assertEqual(p.feed(b"id: before\nretry: 123\n\n"), [])
                    self.assertEqual(p.feed(raw), [])
                    self.assertEqual(p.last_event_id, expected_id)
                    self.assertEqual(p.feed(b"event: keep\ndata: after\n\n"),
                                     [SSEEvent("keep", "after", expected_id, 123)])
                    self.assertEqual(p.finish(), [])
                    p = factory(events="message")
                    want = [e for e in parse_sse(raw) if e.event == "message"]
                    self.assertEqual(p.feed(raw), want)
                    self.assertEqual(p.feed(b"data: after\n\n"),
                                     [SSEEvent("message", "after", "149" if "id:" in template else "")])
                    self.assertEqual(p.finish(), [])

    def test_validation_of_skipped_frames(self):
        cases = [
            (b"event: skip\ndata:\xff\n\n", {}, UnicodeDecodeError),
            (b"event: skip\ndata:1234567\n\n", {"max_line_bytes": 11}, SSELimitError),
            (b"data\ndata\n\n", {"max_data_lines": 1}, SSELimitError),
            (b":ping\ndata\n\n", {"max_event_bytes": 8}, SSELimitError),
            (b"retry: 9999999999999999999\n\n", {}, SSELimitError),
        ]
        for factory in BACKENDS:
            for raw, opts, exc in cases:
                for size in (1, 2, len(raw)):
                    p = factory(events=(), **opts)
                    with self.assertRaises(exc):
                        _events(p, chunks(raw, size), "alternating")
                    with self.assertRaises(RuntimeError):
                        p.feed(b"")

    def test_batches_validate_utf8_in_unselected_content(self):
        raw = (b"event: off\ndata: a\n\n" * 100 + b"event: off\ndata: \x80\n\n"
               + b"event: on\ndata: xyz\n\n" * 100)
        for factory in BACKENDS:
            with self.assertRaises(UnicodeDecodeError):
                factory(events="on").feed(raw)
            p = factory(events="on", errors="replace")
            self.assertEqual(len(p.feed(raw)), 100)
            self.assertEqual(p.finish(), [])


if __name__ == "__main__":
    unittest.main()
