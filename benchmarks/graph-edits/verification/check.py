"""Deterministic boundary and transition probes for graph strategy F."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "F" / "candidate.py"
spec = spec_from_file_location("strategy_f", SOURCE)
F = module_from_spec(spec)
spec.loader.exec_module(F)


def total(*args):
    return sum(args)


def identity(x):
    return x


def equal(a, b):
    return type(a) is type(b) and a == b


class Probe:
    """Recompute every operation in declaration order, even dropped branches."""

    def __init__(self, initial, nodes, targets, observe=False):
        self.state = list(initial)
        self.nodes = nodes
        self.targets = targets
        self.kept = []
        self.calls = []
        live = set(targets)
        for i in reversed(range(len(nodes))):
            if len(initial) + i in live:
                live.update(nodes[i][1])
        self.live = tuple(sorted(live))

        def observed(i, fn):
            def evaluate(*args):
                self.calls.append(i)
                return fn(*args)
            return evaluate

        if observe:
            nodes = tuple((observed(i, fn), parents) for i, (fn, parents) in enumerate(nodes))
        self.graph = F.make(initial, nodes, targets)
        self.step({})

    def step(self, edits):
        before = tuple(edits.items())
        for k, value in before:
            self.state[k] = value
        values = self.state.copy()
        for fn, parents in self.nodes:
            values.append(fn(*(values[k] for k in parents)))
        expected = tuple(values[k] for k in self.targets)
        self.calls.clear()
        actual = self.graph.apply(edits)
        if tuple(edits.items()) != before:
            raise AssertionError("edits mutated")
        if type(actual) is not tuple or len(actual) != len(expected) or not all(
                equal(x, y) for x, y in zip(actual, expected)):
            raise AssertionError((len(self.kept), before, actual, expected))
        for i in self.live:
            if not equal(self.graph.values[i], values[i]):
                raise AssertionError(("stale live slot", i, before))
        if self.calls != sorted(set(self.calls)):
            raise AssertionError(("repeated or out-of-order operation", self.calls))
        self.kept.append((actual, expected))
        return len(self.calls)

    def check_old_answers(self):
        for actual, expected in self.kept:
            if len(actual) != len(expected) or not all(equal(x, y) for x, y in zip(actual, expected)):
                raise AssertionError("previous answer changed")


def suffixes():
    # Input i reaches exactly the indicated suffix of a 120-operation chain.
    lengths = (120, 120, 10, 11, 104, 105, 12, 13, 0, 0, 0)
    m = len(lengths)
    nodes = []
    for i in range(120):
        prior = (m + i - 1,) if i else ()
        keys = tuple(k for k, n in enumerate(lengths) if n == 120 - i)
        nodes.append((total, prior + keys))
    return (0,) * m, tuple(nodes), (m + 119, 8, m + 119, 9)


def boundary(extra):
    m = 6144 + extra
    nodes = []
    for i in range(2048):
        prior = (m + i - 1,) if i else ()
        nodes.append((total, prior + (3 * i, 3 * i + 1, 3 * i + 2)))
    return (0,) * m, tuple(nodes), (m + 2047, 0, m + 2047)


class Checks(unittest.TestCase):
    def probe(self, args, observe=True):
        p = Probe(*args, observe=observe)
        self.addCleanup(p.check_old_answers)
        return p

    def test_selection_edges_and_target_only(self):
        p = self.probe(suffixes())
        g = p.graph
        self.assertEqual(p.step({0: 1}), 120)
        self.assertEqual(g.modes[1], F._SELECT)
        first = g.last_plan
        self.assertEqual(p.step({1: 2}), 120)  # Different input, same direct events.
        self.assertIs(g.last_plan, first)
        self.assertIsNone(g.reach)
        self.assertEqual(p.step({2: 3}), 10)   # Exactly 1/12 uses events.
        self.assertIsNotNone(g.reach)
        self.assertIsNone(g.trigger)
        self.assertIsNone(g.last_plan)
        for key, n in ((3, 11), (4, 104)):
            self.assertEqual(p.step({key: 1}), n)
            self.assertIsNone(g.last_plan)
            self.assertEqual(p.step({key: 2}), n)
            remembered = g.last_plan
            self.assertEqual(len(remembered), n)
            self.assertEqual(p.step({key: 3}), n)
            self.assertIs(g.last_plan, remembered)
        self.assertEqual(p.step({5: 1}), 120)  # Exactly 7/8 chooses the full plan.
        self.assertEqual(p.step({8: b"X"}), 0)
        self.assertEqual(p.step({8: "X"}), 0)
        self.assertEqual(p.step({8: None, 9: b""}), 0)
        self.assertEqual(p.step({10: 12}), 0)
        self.assertEqual(p.step({4: 4}), 104)
        self.assertIs(g.last_plan, remembered)

    def test_shared_trigger_and_mask_across_groups(self):
        p = self.probe(suffixes())
        g = p.graph
        p.step({0: 1})
        old = g.trigger
        self.assertEqual(p.step({2: 1, 6: 1}), 12)
        self.assertEqual(g.modes[2], F._EVENTS)  # Exactly 10% visited.
        self.assertEqual(p.step({7: 1, 2: 2}), 13)
        self.assertEqual(g.modes[2], F._SELECT)
        self.assertNotEqual(g.trigger, old)
        self.assertEqual(p.step({2: 3, 7: 2}), 13)
        self.assertIsNone(g.reach)
        self.assertEqual(p.step({0: 2}), 120)
        self.assertIsNone(g.trigger)
        self.assertEqual(p.step({4: 1}), 104)
        self.assertEqual(p.step({4: 2, 2: 4}), 104)
        shared = g.last_plan
        self.assertEqual(len(shared), 104)
        self.assertEqual(p.step({4: 3}), 104)
        self.assertIs(g.last_plan, shared)

    def test_full_copy_late_gate_and_hidden_changes(self):
        m = 14
        nodes = [(total, tuple(range(9)))]
        for i in range(1, 120):
            prev = m + i - 1
            if i == 16:
                nodes.append((lambda x, flag: x if flag else 0, (prev, 9)))
            else:
                nodes.append((identity, (prev,)))
        p = self.probe(((0,) * m, tuple(nodes), (m + 119,) * 2))
        g = p.graph
        self.assertEqual(g.live, 10)
        self.assertEqual(p.step(dict.fromkeys(range(8), 1)), 120)
        self.assertEqual(g.modes[4], F._FULL)
        # Gate and final summand occur AFTER eight effective edits.
        changes = {11: None, **dict.fromkeys(range(8), 2), 9: 1, 8: 5}
        self.assertEqual(p.step(changes), 120)
        self.assertEqual(g.result, (21, 21))
        # Ten entries, only seven changed live inputs. Use the smaller group.
        self.assertEqual(p.step({**dict.fromkeys(range(7), 3), 7: 2, 11: None, 12: "x"}), 120)
        self.assertEqual(g.modes[3:5], [F._SELECT, F._FULL])
        p.step(dict.fromkeys(range(7), 4))
        p.step({0: 5, 1: 5, 2: 5, 3: 5, 4: 3, 5: 3, 6: 3, 7: 1})
        self.assertEqual(g.modes[4], F._EVENTS)  # Broad cancellation.
        self.assertEqual(p.step({9: 0}), 104)
        self.assertEqual(g.modes[1], F._SELECT)
        self.assertEqual(p.step({0: 6}), 120)
        self.assertEqual(g.modes[1], F._EVENTS)
        self.assertEqual(p.step({9: 1}), 104)
        self.assertEqual(g.result, (36, 36))

    def test_prior_trigger_survives_intermediate_equality(self):
        nodes = [(identity, (0,))]
        for i in range(1, 30):
            fn = (lambda x: min(1, x)) if i == 17 else identity
            nodes.append((fn, (i + 1,)))
        p = self.probe(((0, None), tuple(nodes), (31, 1)))
        self.assertEqual(p.step({0: 1}), 30)
        learned = p.graph.last_plan
        self.assertEqual(p.step({0: 2}), 30)  # Stable output returns to events.
        self.assertEqual(p.graph.modes[1], F._EVENTS)
        self.assertEqual(p.step({0: 3}), 18)  # Stops at the clamp.
        self.assertEqual(p.graph.modes[1], F._SELECT)
        self.assertIs(p.graph.last_plan, learned)
        self.assertEqual(p.step({0: 4}), 30)  # Original uncut plan still covers the path.
        self.assertEqual(p.step({0: -3}), 30)

    def test_switch_skips_the_gap_before_pending_events(self):
        nodes = [(identity, (0,))] * 16 + [(identity, (4,))] * 4
        nodes += [(identity, (1,)), (identity, (4,)), (total, (20, 2)),
                  (total, (25, 27, 3, 27))]
        p = self.probe(((0,) * 5, tuple(nodes), tuple(range(29))))
        p.step({3: 5, 2: 7, 1: 11, 0: 13})
        self.assertEqual(p.graph.modes[3], F._FULL)
        # Nodes 16 to 19 are settled. Node 21 is unchanged but lies in the suffix.
        self.assertEqual(p.calls, list(range(16)) + [20, 21, 22, 23])
        p.step({4: 1})

    def test_events_cutoffs_constants_and_stops(self):
        for n, ran, cuts, mode in (
            (10, 8, (), F._SELECT), (10, 9, (), F._FULL),
            (40, 15, range(5), F._SELECT), (40, 15, range(6), F._EVENTS),
            (120, 15, (), F._SELECT), (120, 16, (0, 1), F._FULL),
            (120, 16, (0, 1, 2), F._SELECT), (120, 16, (1, 15), F._SELECT),
        ):
            with self.subTest(n=n, ran=ran, cuts=cuts):
                nodes = [(lambda: 4, ())]
                for i in range(n):
                    fn = (lambda x: 0) if i in cuts else identity
                    nodes.append((fn, (0,) if i < ran else (1,)))
                p = self.probe(((0,), tuple(nodes), tuple(range(n + 2))))
                self.assertEqual(p.step({0: 1}), ran)
                self.assertEqual(p.graph.modes[1], mode)
                p.step({0: 2})
                p.step({0: 0})

    def test_wide_boundary_and_churn(self):
        p = self.probe(boundary(0), False)
        g = p.graph
        self.assertEqual(len(g.values) * len(g.plan), 2**24)
        p.step({0: 1})
        self.assertEqual(g.modes[1], F._SELECT)
        p.step({3: 1})
        index = g.reach
        self.assertIsNotNone(index)
        self.assertIsNone(g.nodes)
        self.assertLessEqual(sum((v.bit_length() + 7) // 8 for v in index), 2**24)
        for i in range(32):
            j = 300 + i * 83 % 1450
            p.step({3 * j: 1})
            self.assertIsNone(g.last_plan)
            p.step({3 * j: 2})
            self.assertEqual(len(g.last_plan), 2048 - j)
            self.assertIs(g.reach, index)

        q = self.probe(boundary(1))
        self.assertIsNone(q.graph.modes)
        self.assertIsNone(q.graph.nodes)
        self.assertLessEqual(max(q.graph.inputs), 3)
        self.assertEqual(q.step({6144: 9}), 0)
        self.assertEqual(q.step({0: 1}), 2048)
        self.assertEqual(q.step(dict.fromkeys(range(10), 2)), 2048)
        self.assertIsNone(q.graph.reach)

    def test_empty_constant_and_single_results(self):
        for targets in ((), (0,), (1,), (2,), (3,), (2, 3, 0, 2)):
            p = self.probe(((None,), ((lambda: b"X", ()), (identity, (1,)),
                                      (identity, (0,))), targets))
            for value in (b"X", "X", None, -(2**63), 2**63 - 1):
                p.step({0: value})
        self.probe(((), (), ())).step({})
        self.probe(((), ((lambda: "constant", ()),), (0,))).step({})

    def test_changing_edit_shapes(self):
        class Pick:
            __hash__ = None

            def __call__(self, *args):
                return args[len(repr(args[0])) % len(args)] if args else None

        rng = Random(683215)
        values = (None, 0, 1, -(2**63), 2**63 - 1, "a", b"a", b"\0", "")
        pick = Pick()
        for m in (9, 16, 17, 31, 32, 33):
            nodes = tuple((pick, tuple(rng.choices(range(i), k=rng.randrange(7))))
                          for i in range(m, m + 90))
            targets = tuple(range(m + 89, m + 26, -2)) + (1, 1, 3)
            p = self.probe(((0,) * m, nodes, targets), False)
            edits = {}
            for n in (1, 2, 3, 7, 8, 9, 15, 16, 17, m, m - 1, 0) * 9:
                edits.clear()
                for key in rng.sample(range(m), min(n, m)):
                    edits[key] = rng.choice(values)
                p.step(edits)
            edits.clear()


def memory(extra):
    """Stress nearly full-sized, independently allocated descendant masks."""
    from array import array
    import gc
    import tracemalloc

    m = 6144 + extra
    common = tuple(range(6100))
    varying = {300 + i * 30: (6100 + i,) for i in range(44)}
    nodes = []
    for i in range(2048):
        prior = (m + i - 1,) if i else ()
        branch = common if i in (0, 2047) else varying.get(i, ())
        nodes.append((total, prior + branch))
    args = (0,) * m, tuple(nodes), (m + 2047, 0, m + 2047)
    samples = array("Q", [0, 0])  # Recording a number must not grow a Python list.
    gc.collect()
    tracemalloc.start()
    try:
        graph = F.make(*args)
        if graph.apply({}) != (0, 0, 0) or graph.apply({0: 1}) != (2, 1, 2):
            raise AssertionError("initial sum")
        before = tracemalloc.get_traced_memory()[0]
        for cycle in range(2):
            for k in range(6100, 6144):
                for x in (1, 0):
                    # Source 0 appears twice. Each varying source is used once.
                    if graph.apply({k: x}) != (2 + x, 1, 2 + x):
                        raise AssertionError(("changed sum", k, x))
            gc.collect()
            samples[cycle] = tracemalloc.get_traced_memory()[0]
        peak = tracemalloc.get_traced_memory()[1]
        if (graph.reach is None) != bool(extra):
            raise AssertionError("expected switch at mask limit")
    finally:
        tracemalloc.stop()
    print(f"inputs={m} before={before} cycle1={samples[0]} cycle2={samples[1]} peak={peak}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--memory"]:
        memory(0)
        memory(1)
    else:
        unittest.main()
