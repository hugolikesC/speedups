"""Portable routing profiles carry labels and names, never callable objects."""
import json
from struct import unpack
import unittest

from speedups.accelerator import Accelerator, _stamp
from speedups._tune import Tuned


def example(label):
    return len(label) if isinstance(label, tuple) else 1


def calibrated(samples, group=None, method="option"):
    # Every measured reference costs 20, every alternative 1.
    times = iter([0] + [0, 20, 20, 21] * len(samples) + [21 * len(samples)])
    return Tuned(example, {method: example}, samples, group=group, rounds=1,
                 min_gain=10, max_loss=20, verify=True, clock=lambda: next(times))


class Profiles(unittest.TestCase):
    def test_restored_plan_keeps_routes_without_training(self):
        data = calibrated((2,), lambda x: x % 2).profile("band-3")
        self.assertIs(type(data), bytes)
        self.assertEqual(json.loads(data)["revision"], "band-3")
        seen = []

        def actual(job):
            seen.append(job)
            return 1 if job != 6 else NotImplemented

        deployed = Accelerator().restore(example, {"option": actual}, data,
                                           revision="band-3", group=lambda x: x % 2)
        self.assertEqual(seen, [])
        self.assertEqual(deployed.timings, ())
        self.assertEqual(deployed.elapsed_ns, 0)
        self.assertEqual(deployed.name_for(4), "option")
        self.assertEqual(deployed.name_for(5), "reference")
        self.assertEqual(tuple(map(deployed, (4, 5, 6))), (1, 1, 1))
        self.assertEqual(seen, [4, 6])
        self.assertEqual(data, deployed.profile("band-3"))

    def test_type_preserving_groups_and_bit_patterns(self):
        def tag(x):
            return x

        nan1 = unpack(">d", bytes.fromhex("7ff8000000000123"))[0]
        nan2 = unpack(">d", bytes.fromhex("7ff8000000000124"))[0]
        labels = (False, True, 0, 1, 0.0, -0.0, complex(-0.0, 0.0), None, nan1,
                  (0, True, (1.5, b"xx")), -2**20000, b"xyz", "xyz", "é", "\ud800\udc00")
        plan = calibrated(labels, tag, "calcul")
        data = plan.profile("résumé-1")
        self.assertEqual(len(plan.decisions), len(labels))
        loaded = Accelerator(verify=True).restore(
            example, {"calcul": example}, data, revision="résumé-1", group=tag)
        self.assertEqual(loaded.profile("résumé-1"), data)
        self.assertEqual([_stamp(d.group) for d in loaded.decisions], list(map(_stamp, labels)))
        self.assertEqual(tuple(map(loaded, labels)), tuple(map(example, labels)))
        self.assertEqual(loaded.name_for(nan2), "reference")
        self.assertEqual(loaded.name_for(-2**20000), "calcul")
        self.assertEqual(loaded.name_for("\U00010000"), "reference")

    def test_live_verification_is_owned_by_loading_engine(self):
        profile = calibrated((1,)).profile("live")
        deployed = Accelerator(verify=True).restore(
            example, {"option": lambda job: True}, profile, revision="live")
        with self.assertRaises(AssertionError):
            deployed(3)

    def test_revision_grouping_and_method_guards(self):
        plan = calibrated((1,))
        data = plan.profile("v1")
        restore = Accelerator().restore
        with self.assertRaises(ValueError):
            restore(example, {"option": example}, data, revision="v2")
        with self.assertRaises(ValueError):
            restore(example, {"alternative": example}, data, revision="v1")
        with self.assertRaises(ValueError):
            restore(example, {"option": example}, data, revision="v1", group=abs)
        with self.assertRaises(TypeError):
            restore(example, {"option": example}, data.decode(), revision="v1")
        with self.assertRaises(ValueError):
            plan.profile("")
        with self.assertRaises(TypeError):
            plan.profile(1)

    def test_corrupt_or_ambiguous_data(self):
        data = calibrated((1,), abs).profile("v")
        base = json.loads(data)

        def change(**kw):
            return json.dumps(base | kw, separators=(",", ":")).encode("ascii")

        row = base["choices"][0]
        for invalid in (data[:-1], b"{}", b"null", data + b" ", b"[]", b"\xff",
                        change(format="future"), change(extra=1), change(grouped=1),
                        change(choices=[]), change(choices=[row, row]), change(choices=[None]),
                        change(choices=[[{"float": "01"}, "option"]]),
                        change(choices=[[{"bad": "01"}, "option"]]),
                        change(choices=[[{"int": "0x01"}, "option"]]),
                        change(choices=[[1.5, "option"]]),
                        data.replace(b'"revision":', b'"revision":"v","revision":')):
            with self.assertRaises(ValueError):
                Accelerator().restore(example, {"option": example}, invalid,
                                      revision="v", group=abs)

    def test_training_inputs_are_absent_when_labels_are_small(self):
        marker = b"example-payload-should-be-absent"
        group = lambda job: len(job) >= 16
        plan = Accelerator().tune(len, {"other": len}, (marker,), group=group)
        data = plan.profile("v1")
        self.assertNotIn(marker, data)
        self.assertNotIn(marker.hex().encode(), data)
        self.assertNotIn(b"timings", data)
        loaded = Accelerator().restore(len, {"other": len}, data, revision="v1", group=group)
        self.assertEqual(loaded.decisions, plan.decisions)
        self.assertEqual(loaded(marker), len(marker))


if __name__ == "__main__":
    unittest.main()
