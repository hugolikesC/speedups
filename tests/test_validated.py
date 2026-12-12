"""Differential edit-stream checks. Run under ordinary Python and -bb."""

from itertools import product
import sys
import unittest

from speedups.validated import map_edits


def lookup(request, read):
    return read(request)


def follow(request, read):
    """Follow at most four redirects, permitting cycles and missing endpoints."""
    for _ in range(4):
        value = read(request)
        if type(value) is not str:
            return read("fallback") if value is None else value
        request = value
    return read(request)


class TestValidated(unittest.TestCase):
    def assert_row(self, actual, expected):
        self.assertIs(type(actual), list)
        self.assertEqual(len(actual), len(expected))
        for got, want in zip(actual, expected):
            self.assertIs(type(got), type(want))
            self.assertEqual(got, want)

    def compare(self, evaluate, initial, frames):
        """Check typing and all past results against an uncached snapshot."""
        state = initial.copy()
        saved = [(edits.copy(), ids.copy()) for edits, ids in frames]
        original = initial.copy()
        actual = list(map_edits(evaluate, initial, iter(frames)))
        self.assertEqual(initial, original)
        self.assertEqual(frames, saved)
        self.assertEqual(len(actual), len(saved))
        self.assertEqual(len(set(map(id, actual))), len(actual))
        for row, (edits, requests) in zip(actual, saved):
            for key, value in edits.items():
                if value is None:
                    state.pop(key, None)
                else:
                    state[key] = value
            self.assert_row(row, [evaluate(r, state.get) for r in requests])
        return actual

    def test_dashboard_after_silent_edit_and_drill_down(self):
        # Regression for the original E policy's obsolete full-panel answer.
        panel = list(map(str, range(24)))
        frames = [({}, panel.copy()), ({"0": 5}, []), ({}, ["0"]),
                  (dict.fromkeys(panel[3:], 1), panel.copy())]
        out = self.compare(lookup, {}, frames)
        self.assert_row(out[-1], [5, None, None] + [1]*21)

    def test_two_counters_in_five_positions(self):
        # A second E regression, with four positions using the same request.
        frames = [({}, list("abbbb")), ({"a": 1}, list("abbbb")),
                  ({"a": 2}, list("abbbb")), ({"a": 3}, []),
                  ({}, ["a"]), ({"b": 4}, list("abbbb"))]
        out = self.compare(lookup, {}, frames)
        self.assert_row(out[-1], [3, 4, 4, 4, 4])

    def test_same_answer_with_a_new_read_set(self):
        def subtotal(request, read):
            n = read("size")
            if n is None:
                return None
            return sum(read(str(i)) or 0 for i in range(n))

        rows = ["total", "total"]
        out = self.compare(subtotal, {}, [
            ({}, rows), ({"size": 1}, rows), ({"size": 83}, rows),
            ({"82": 9}, rows), ({"0": 9, "size": 1}, rows),
            ({"0": 2}, rows), ({"size": None}, []), ({"0": 7}, []),
            ({"82": 3}, rows), ({"size": 83}, rows), ({"82": None}, rows),
        ])
        self.assertEqual([row[0] for row in out if row], [None, 0, 0, 9, 9, 2, None, 10, 7])

    def test_no_reads_and_false_like_answers(self):
        answers = (False, 0, None, b"", "", True, 1)

        def constant(request, read):
            return answers[int(request)]

        ids = list("0123456012")
        self.compare(constant, {}, [
            ({}, ids), ({}, ids.copy()), ({"0": "changed"}, ids),
            ({"1": 1, "2": b""}, ids), ({}, ids[::-1]), ({"0": None}, ids),
        ])

    def test_value_types_on_all_layout_paths(self):
        # In -bb even comparing b"1" with "1" can raise BytesWarning.
        def typed(request, read):
            value = read("cell")
            if request == "kind":
                return False if type(value) is bytes else 0
            return value

        ids = ["value", "kind", "value"]
        changes = [b"1", "1", b"1", 1, b"", "", 0, None, 0, sys.hash_info.modulus, 0]
        for path in ("single", "multiple", "returning"):
            with self.subTest(path=path):
                frames = [({}, ids), ({}, ids.copy())]
                for i, value in enumerate(changes):
                    patch = {"cell": value}
                    if path == "multiple":
                        patch["unrelated"] = i
                    if path == "returning":
                        frames.append((patch, []))
                        patch = {"unrelated": i}
                    frames.append((patch, ids.copy()))
                self.compare(typed, {"cell": "1"}, frames)

    def test_forward_only_recycled_input_and_independent_results(self):
        steps = [
            ({"a": 1, "b": 2}, "aab"), ({}, "aab"), ({}, "bba"),
            ({"a": 3}, "bba"), ({"b": None}, ""), ({"a": 7}, ""),
            ({}, "ab"), ({"a": 8, "b": 9}, "ab"), ({}, "aba"),
        ]
        edits, requests = {}, []
        demand = 0

        def supply():
            for i, (patch, layout) in enumerate(steps):
                self.assertEqual(i, demand, "read ahead")
                edits.clear()
                edits.update(patch)
                requests[:] = layout
                yield edits, requests
                self.assertEqual((edits, requests), (patch, list(layout)))

        iterator = map_edits(lookup, {}, supply())
        self.assertIs(iter(iterator), iterator)
        saved = []
        for expected in ([1, 1, 2], [1, 1, 2], [2, 2, 1], [2, 2, 3], [], [],
                         [7, None], [8, 9], [8, 9, 8]):
            row = next(iterator)
            self.assertIsNot(row, requests)
            self.assert_row(row, expected)
            if demand in (0, 4):
                row[:] = ["caller changed this list"]
            saved.append((row, row.copy()))
            demand += 1
        with self.assertRaises(StopIteration):
            next(iterator)
        self.assertEqual(len({id(r) for r, _ in saved}), len(steps))
        for row, unchanged in saved:
            self.assert_row(row, unchanged)

    def test_every_small_redirect_graph(self):
        # Dynamically chosen keys, self-loops, two-cycles and fallback reads.
        values = [None, "a", "b", "c", 0, b"a"]
        panel = ["a", "b", "c", "a", ""]
        frames = [({}, []), ({"fallback": 42}, panel)]
        for i, state in enumerate(product(values, repeat=3)):
            patch = dict(zip("abc", state))
            frames.append((patch, [] if i % 5 == 0 else panel.copy()))
            frames.append(({"fallback": i}, panel.copy()))
            frames.append(({}, panel[::-1] if i % 7 == 0 else panel.copy()))
        self.compare(follow, {"": "a"}, frames)

    def test_skip_when_values_return_before_demand(self):
        calls = []

        def observed(request, read):
            calls.append(request)  # Count executions without changing any answer.
            return read(request)

        frames = [({}, ["x", "x"]), ({"x": 6}, []), ({"x": 5}, []),
                  ({"other": 0}, ["x"]), ({"x": 7}, ["x"]), ({}, ["x"])]
        out = list(map_edits(observed, {"x": 5}, iter(frames)))
        self.assertEqual(out, [[5, 5], [], [], [5], [7], [7]])
        self.assertEqual(calls, ["x", "x"])

    def test_separate_iterators_do_not_share_state(self):
        initial = {"x": 3}
        left = map_edits(lookup, initial, iter([({}, ["x"]), ({"x": None}, ["x"])]))
        right = map_edits(lookup, initial, iter([({"x": 8}, ["x"]), ({}, ["x"])]))
        self.assertEqual([next(left), next(right), next(left), next(right)], [[3], [8], [None], [8]])
        self.assertEqual(initial, {"x": 3})
        self.assertEqual(list(map_edits(lookup, initial, iter(()))), [])

    def test_exception_stops_at_failing_request(self):
        class Halt(Exception):
            pass

        def evaluate(request, read):
            if request == "late" and read("fail") is not None:
                self.fail("evaluated a later request")
            if request == "bad" and read("fail") is not None:
                raise Halt
            return read(request)

        def source():
            yield {}, ["ok", "bad", "late"]
            yield {"fail": 1}, ["ok", "bad", "late"]
            self.fail("consumed a frame after the exception")

        iterator = map_edits(evaluate, {"ok": 4}, source())
        first = next(iterator)
        with self.assertRaises(Halt):
            next(iterator)
        self.assert_row(first, [4, None, None])

    def test_callback_stopiteration_does_not_truncate_the_stream(self):
        def evaluate(request, read):
            if request == "fail":
                raise StopIteration("callback ended")
            return read(request)

        frames = [({}, ["first"]), ({}, ["fail", "later"]), ({}, [])]
        with self.assertRaises(RuntimeError):
            list(map_edits(evaluate, {}, iter(frames)))


if __name__ == "__main__":
    unittest.main()
