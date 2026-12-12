"""Black-box checks for bounded incremental evaluation."""

from collections import UserDict
from collections.abc import Mapping
from random import Random
from types import MappingProxyType
import unittest

from speedups import TrackedMap


def lookup(request, read):
    return read(request)


class StringSubclass(str):
    pass


class IntSubclass(int):
    pass


class BytesSubclass(bytes):
    pass


class HookMapping(Mapping):
    """Invoke user code when the mapper starts reading the keys."""

    def __init__(self, hook):
        self.hook = hook

    def __iter__(self):
        self.hook()
        return iter(("x",))

    def __len__(self):
        return 1

    def __getitem__(self, key):
        if key != "x":
            raise KeyError(key)
        return 99


class TestTrackedMap(unittest.TestCase):
    def assert_live(self, mapper, entries, edges):
        self.assertEqual((mapper.stats.entries, mapper.stats.edges), (entries, edges))

    def test_typed_answers_duplicates_and_clear(self):
        def evaluate(request, read):
            if request == "flag":
                return False
            if request == "pair":
                return (read("x"), frozenset(("ok",)))
            return read(request)

        initial = UserDict({"zero": 0, "x": b"v"})
        mapper = TrackedMap(evaluate, initial)
        initial["x"] = b"changed"
        ids = ["zero", "missing", "flag", "pair", "flag", "missing"]
        result = mapper(ids)
        self.assertEqual(result, [0, None, False, (b"v", frozenset(("ok",))), False, None])
        self.assertEqual(list(map(type, result)), [int, type(None), bool, tuple, bool, type(None)])
        self.assert_live(mapper, 4, 3)
        first = mapper.stats
        self.assertIsInstance(first, tuple)
        self.assertEqual((first.hits, first.evaluations), (2, 4))
        result[0] = "changed by caller"
        self.assertEqual(mapper(["zero"]), [0])
        self.assertEqual(first.hits, 2)
        mapper.clear()
        self.assert_live(mapper, 0, 0)
        self.assertEqual((mapper.stats.hits, mapper.stats.evaluations), (3, 4))
        self.assertEqual((mapper.stats.evictions, mapper.stats.invalidations), (0, 0))
        self.assertEqual(mapper.update({"x": "v"}), 0)
        self.assertEqual(mapper(["x", "zero"]), ["v", 0])

    def test_dynamic_reads_replace_old_links_and_track_absences(self):
        def resolve(request, read):
            kind = read("route")
            self.assertEqual(read("route"), kind)
            return read("default" if kind is None else "value/" + kind)

        m = TrackedMap(resolve, {"default": "base", "value/a": "A"})
        self.assertEqual(m(["item"]), ["base"])
        self.assert_live(m, 1, 2)
        self.assertEqual(m.update({"route": None, "value/a": "new"}), 0)
        self.assertEqual(m.update({"route": "a", "default": "changed"}), 1)
        self.assertEqual(m(["item"]), ["new"])
        self.assertEqual(m.update({"default": None, "route": "a"}), 0)
        self.assertEqual(m.update({"value/a": None}), 1)
        self.assertEqual(m(["item"]), [None])
        self.assert_live(m, 1, 2)
        self.assertEqual(m.update({"value/a": None}), 0)
        self.assertEqual(m.update({"value/a": b"new"}), 1)
        self.assertEqual(m(["item"]), [b"new"])
        self.assertEqual(m.update({"route": None}), 1)
        self.assertEqual(m(["item"]), [None])
        self.assertEqual(m.update({"value/a": "irrelevant"}), 0)
        self.assertEqual(m.stats.invalidations, 4)

    def test_updates_count_distinct_retired_entries(self):
        def shared(request, read):
            return read("common"), read(request), read("common")

        m = TrackedMap(shared, {"x": "1"})
        self.assertEqual(m(["x", "y", "z"]), [(None, "1", None), (None, None, None),
                                                 (None, None, None)])
        self.assert_live(m, 3, 6)
        patch = UserDict({"x": b"1", "y": 2, "common": 3})
        self.assertEqual(m.update(patch), 3)
        self.assertEqual(m.stats.invalidations, 3)
        self.assert_live(m, 0, 0)
        patch["x"] = "later"
        self.assertEqual(m(["x"]), [(3, b"1", 3)])
        self.assertEqual(m.update(MappingProxyType({"x": b"1"})), 0)
        self.assertEqual(m.update({"x": 1}), 1)
        self.assertEqual(m(["x"]), [(3, 1, 3)])

    def test_type_changes_are_real_edits(self):
        # Also exercises equality under Python's strict -bb mode.
        m = TrackedMap(lookup, {"x": "1"})
        self.assertEqual(m(["x"]), ["1"])
        for value in (b"1", "1", 1, b"1", 1, "1"):
            self.assertEqual(m.update({"x": value}), 1)
            actual = m(["x"])[0]
            self.assertIs(type(actual), type(value))
            self.assertEqual(actual, value)
            self.assertEqual(m.update({"x": value}), 0)

    def test_lru_by_entry_count(self):
        m = TrackedMap(lookup, {}, max_entries=2)
        for key in ("a", "b", "a", "c"):
            self.assertEqual(m([key]), [None])
        self.assert_live(m, 2, 2)
        self.assertEqual((m.stats.hits, m.stats.evaluations, m.stats.evictions), (1, 3, 1))
        self.assertEqual(m.update({"b": 1}), 0)
        self.assertEqual(m.update({"a": 1}), 1)
        self.assertEqual(m(["c"]), [None])
        self.assertEqual(m.stats.hits, 2)

    def test_edge_limit_can_evict_two_lru_entries(self):
        dependencies = {"A": "xyx", "B": "x", "C": "z", "D": "pq"}

        def collect(request, read):
            return tuple(read(k) for k in dependencies[request])

        m = TrackedMap(collect, {}, max_entries=3, max_edges=4)
        for key in ("A", "B", "C"):
            m([key])
        self.assert_live(m, 3, 4)
        m(["A"])
        m(["D"])  # B and C go first. A was just used.
        self.assert_live(m, 2, 4)
        self.assertEqual((m.stats.evictions, m.stats.uncached), (2, 0))
        self.assertEqual(m.update({"x": 1, "y": 2, "z": 3}), 1)
        self.assert_live(m, 1, 2)
        self.assertEqual(m(["D", "A"]), [(None, None), (1, 2, 1)])
        self.assert_live(m, 2, 4)
        self.assertEqual(m.stats.hits, 2)

    def test_oversize_record_does_not_displace_cached_answer(self):
        def collect(request, read):
            return tuple(read(k) for k in request)

        m = TrackedMap(collect, {"a": 1}, max_entries=1, max_edges=1)
        self.assertEqual(m(["aaa"]), [(1, 1, 1)])
        for _ in range(2):
            self.assertEqual(m(["abca"]), [(1, None, None, 1)])
        self.assert_live(m, 1, 1)
        self.assertEqual((m.stats.uncached, m.stats.evictions), (2, 0))
        self.assertEqual(m.update({"b": 1}), 0)
        self.assertEqual(m(["aaa"]), [(1, 1, 1)])
        self.assertEqual(m.stats.hits, 1)

    def test_zero_budget_boundaries(self):
        def evaluate(request, read):
            return 42 if request == "constant" else read("missing")

        for bound, expected in (({"max_edges": 0}, (1, 3, 2, 1)),
                                ({"max_entries": 0}, (0, 4, 4, 0))):
            with self.subTest(bound=bound):
                m = TrackedMap(evaluate, {}, **bound)
                for _ in range(2):
                    self.assertEqual(m(["constant", "read"]), [42, None])
                s = m.stats
                self.assertEqual((s.hits, s.evaluations, s.uncached, s.entries), expected)
                self.assertEqual(s.edges, 0)
                self.assertEqual(m.update({"missing": 7}), 0)

    def test_invalid_limits_and_types(self):
        for name in ("max_entries", "max_edges"):
            for bad in (-1, False, True, 1.0, IntSubclass(1), None):
                with self.subTest(name=name, bad=bad), self.assertRaises(ValueError):
                    TrackedMap(lookup, {}, **{name: bad})
        with self.assertRaises(TypeError):
            TrackedMap(None, {})
        for mapping in ([], None, [("x", 1)], {1: 1}, {StringSubclass("x"): 1},
                        {"x": None}, {"x": True}, {"x": 1.0}, {"x": StringSubclass("v")},
                        {"x": BytesSubclass(b"v")}, {"x": IntSubclass(1)}):
            with self.subTest(mapping=mapping), self.assertRaises(TypeError):
                TrackedMap(lookup, mapping)
        m = TrackedMap(lookup, {})
        for bad in (None, 0, b"x", StringSubclass("x")):
            with self.subTest(bad=bad):
                with self.assertRaises(TypeError):
                    m([bad])
                other = TrackedMap(lambda request, read: read(bad), {})
                with self.assertRaises(TypeError):
                    other(["id"])
                self.assert_live(other, 0, 0)
                self.assertEqual(other.stats.evaluations, 0)

    def test_bad_edits_are_atomic(self):
        for bad in ([], [("x", 2)], {"x": 2, "y": False}, {"x": None, 3: "bad"},
                    {"x": 2, "y": IntSubclass(3)}, {"x": 2, StringSubclass("y"): 3}):
            with self.subTest(edits=bad):
                m = TrackedMap(lookup, {"x": 1})
                m(["x"])
                before = m.stats
                with self.assertRaises(TypeError):
                    m.update(bad)
                self.assertEqual(m.stats, before)
                self.assertEqual(m(["x"]), [1])
                m.clear()
                self.assertEqual(m(["x"]), [1])

    def test_interrupted_mapping_is_atomic(self):
        class Interrupted(HookMapping):
            def __iter__(self):
                yield "x"
                raise RuntimeError("source interrupted")

        m = TrackedMap(lookup, {"x": 1})
        m(["x"])
        before = m.stats
        with self.assertRaisesRegex(RuntimeError, "source interrupted"):
            m.update(Interrupted(None))
        self.assertEqual(m.stats, before)
        m.clear()
        self.assertEqual(m(["x"]), [1])

    def test_stream_consumes_one_frame_at_a_time(self):
        seen = []

        def frames():
            for number, frame in enumerate([({"x": 1}, ["x", "x"]), ({"x": 2}, []),
                                            ({}, ["x"]), ({"x": None}, ["x"])]):
                seen.append(number)
                yield frame

        m = TrackedMap(lookup, {})
        source = m.stream(frames())
        rows = []
        for i in range(4):
            rows.append(next(source))
            self.assertEqual(seen, list(range(i+1)))
        with self.assertRaises(StopIteration):
            next(source)
        self.assertEqual(rows, [[1, 1], [], [2], [None]])
        self.assertEqual(len({id(row) for row in rows}), 4)
        self.assertEqual(m.stats.invalidations, 2)

    def test_failure_keeps_prior_success_and_committed_edit(self):
        class Failed(Exception):
            pass

        def evaluate(request, read):
            if request == "bad":
                read("orphan")
                raise Failed
            return read("x")

        m = TrackedMap(evaluate, {"x": 1}, max_entries=1)
        with self.assertRaises(Failed):
            m(["ok", "bad", "never"])
        self.assert_live(m, 1, 1)
        self.assertEqual((m.stats.evaluations, m.stats.evictions, m.stats.uncached), (1, 0, 0))
        self.assertEqual(m.update({"orphan": 1}), 0)
        self.assertEqual(m(["ok"]), [1])
        self.assertEqual(m.stats.hits, 1)
        with self.assertRaises(Failed):
            next(m.stream(iter([({"x": 5}, ["bad"])])))
        self.assert_live(m, 0, 0)
        self.assertEqual((m.stats.invalidations, m.stats.evaluations), (1, 1))
        self.assertEqual(m(["ok"]), [5])

    def test_callback_stopiteration_cannot_end_a_stream_silently(self):
        def evaluate(request, read):
            if request == "stop":
                raise StopIteration("callback")
            return read(request)

        m = TrackedMap(evaluate, {"a": 9})
        with self.assertRaises((StopIteration, RuntimeError)):
            m(["a", "stop", "b"])
        self.assertEqual(m.stats.evaluations, 1)
        with self.assertRaises(RuntimeError):
            list(m.stream([({}, ["stop"]), ({}, ["b"])]))
        self.assertEqual(m(["a"]), [9])
        self.assertEqual((m.stats.hits, m.stats.evaluations), (1, 1))

    def test_reader_expires_after_success_and_failure(self):
        readers = []

        def evaluate(request, read):
            if readers:
                with self.assertRaises(RuntimeError):
                    readers[0]("new")
            readers.append(read)
            if request == "bad":
                raise KeyError("failed")
            return read(request)

        m = TrackedMap(evaluate, {"x": 1})
        self.assertEqual(m(["x", "y"]), [1, None])
        with self.assertRaises(KeyError):
            m(["bad"])
        for read in readers:
            with self.assertRaises(RuntimeError):
                read("new")
        self.assertEqual(m.update({"new": 5}), 0)

    def test_reentrant_callbacks(self):
        def evaluate(request, read):
            if request == "outer":
                for nested in (lambda: m.update({"x": 2}), m.clear,
                               lambda: m(["inner"]), lambda: next(m.stream([({}, ["inner"])]))):
                    with self.assertRaises(RuntimeError):
                        nested()
            return read("x")

        m = TrackedMap(evaluate, {"x": 1})
        self.assertEqual(m(["outer"]), [1])
        self.assertEqual(m.stats.evaluations, 1)
        self.assertEqual(m.update({"x": 3}), 1)
        self.assertEqual(m(["inner"]), [3])

    def test_reentrant_input_code(self):
        m = TrackedMap(lookup, {"x": 1})
        self.assertEqual(m(["x"]), [1])

        def requests():
            m.clear()
            yield "x"

        with self.assertRaises(RuntimeError):
            m.update(HookMapping(m.clear))
        self.assert_live(m, 1, 1)
        with self.assertRaises(RuntimeError):
            m(requests())
        self.assert_live(m, 1, 1)
        self.assertEqual(m(["x"]), [1])

    def test_reentrant_frame_source_and_unpacking(self):
        class Reenter:
            def __init__(self, items):
                self.items = items

            def __iter__(self):
                m.update({"x": 2})
                return iter(self.items)

        def frames():
            m.update({"x": 2})
            yield {}, ["x"]

        for stage, source in (("iter", Reenter([({}, ["x"])])), ("next", frames()),
                              ("unpack", [Reenter(({}, ["x"]))])):
            with self.subTest(stage=stage):
                m = TrackedMap(lookup, {"x": 1})
                m(["x"])
                before = m.stats
                with self.assertRaises(RuntimeError):
                    next(m.stream(source))
                self.assertEqual(m.stats, before)
                self.assertEqual(m(["x"]), [1])

    def test_differential_over_dirty_and_repeated_branches(self):
        def evaluate(request, read):
            key = read("switch")
            if type(key) is bytes:
                key = key.decode("ascii")
            target = request if key is None else str(key)
            result = read(target)
            return (read("switch"), result, read("extra") if result is None else None)

        rng = Random(9475)
        keys = ["switch", "extra", "0", "1", "other", ""]
        values = [None, 0, 1, b"", b"1", "", "0", "other", "extra"]
        frames = [({rng.choice(keys): rng.choice(values) for _ in range(rng.randrange(5))},
                   rng.choices(keys, k=rng.randrange(9))) for _ in range(140)]
        state, expected = {}, []
        for edits, ids in frames:
            state.update(edits)
            expected.append([evaluate(r, state.get) for r in ids])
        for entries, edges in ((0, 0), (1, 1), (2, 4), (12, 24)):
            m = TrackedMap(evaluate, {}, max_entries=entries, max_edges=edges)
            actual = []
            for row in m.stream(iter(frames)):
                actual.append(row)
                self.assertLessEqual(m.stats.entries, entries)
                self.assertLessEqual(m.stats.edges, edges)
            self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
