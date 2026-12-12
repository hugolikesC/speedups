"""End-to-end identity checks using local functions and no timing assumptions."""

import json
import unittest

if __package__ and "." in __package__:
    from ..dispatch import Job, Operation, Ref, Scope, dispatch
else:
    from dispatch import Job, Operation, Ref, Scope, dispatch


def describe(args):
    # Returning text makes Python's False == 0 == -0.0 irrelevant to the test.
    return json.dumps(args["payload"], ensure_ascii=True, separators=(",", ":"))


class DispatchKeyTests(unittest.TestCase):
    def check_batch(self, jobs, registry, expected, executed, **options):
        batch = dispatch(jobs, registry, **options)
        self.assertIsInstance(batch.results, tuple)
        self.assertEqual(batch.skipped, 0)
        self.assertEqual([r.id for r in batch.results], [j.id for j in jobs])
        self.assertEqual([r.error for r in batch.results], [None] * len(jobs))
        self.assertEqual([r.value for r in batch.results], expected)
        self.assertEqual((batch.executed, batch.reused), (executed, len(jobs) - executed))
        return batch

    def test_types_and_signed_zero(self):
        inputs = [None, False, True, 0, 1, 0.0, -0.0, 1.0, "0", [0], [0.0], {}, "é", "e\u0301"]
        values = inputs + inputs[::-1]
        jobs = [Job(f"task-{i}", "describe", {"payload": value})
                for i, value in enumerate(values)]
        expected = [describe({"payload": x}) for x in values]
        registry = {"describe": Operation(describe, pure=True)}
        for workers in (1, 4):
            with self.subTest(workers=workers):
                self.check_batch(jobs, registry, expected, len(inputs), workers=workers)

    def test_order_is_recursive_and_per_operation(self):
        first = [{"b": 1, "a": 2}, {"c": 3}]
        second = [{"a": 2, "b": 1}, {"c": 3}]

        def keys(args):
            return [list(d) for d in args["payload"]]

        def sorted_keys(args):
            return [sorted(d) for d in args["payload"]]

        registry = {
            "ordered": Operation(keys, pure=True),
            "sorted": Operation(sorted_keys, pure=True, order_insensitive=True),
        }
        jobs = [Job(str(i), name, {"payload": data})
                for i, (name, data) in enumerate([
                    ("ordered", first), ("ordered", second), ("sorted", first),
                    ("sorted", second), ("sorted", second[::-1]), ("ordered", first)])]
        ab, ba = [["a", "b"], ["c"]], [["b", "a"], ["c"]]
        self.check_batch(jobs, registry, [ba, ab, ab, ab, ab[::-1], ba], 4)
        self.assertEqual(list(first[0]), ["b", "a"])

    def test_nested_mutation_isolation(self):
        original = {"payload": [{"items": ["source"]}]}

        def transform(local):
            local["payload"][0]["items"].append("worker")
            return local

        jobs = [Job("first", "transform", original),
                Job("second", "transform", original)]
        expected = {"payload": [{"items": ["source", "worker"]}]}
        result = self.check_batch(jobs, {"transform": Operation(transform, pure=True)},
                                  [expected, expected], 1)
        self.assertEqual(original, {"payload": [{"items": ["source"]}]})
        result.results[0].value["payload"][0]["items"].append("consumer")
        self.assertEqual(result.results[1].value, expected)
        self.assertEqual(original, {"payload": [{"items": ["source"]}]})

    def test_identity_after_binding(self):
        def produce(args):
            return args["value"]

        registry = {"seed": Operation(produce, pure=True),
                    "describe": Operation(describe, pure=True)}
        jobs = [
            Job("a", "seed", {"value": False}),
            Job("b", "seed", {"value": 0}),
            Job("direct", "describe", {"payload": False}),
            Job("via-a", "describe", bindings={"payload": Ref("a")}),
            Job("via-b", "describe", bindings={"payload": Ref("b")}),
        ]
        self.check_batch(jobs, registry, [False, 0, "false", "false", "0"], 4, workers=1)

    def test_bound_copies_and_submitted_snapshots(self):
        source = {"rows": [{"items": [1]}]}

        def change_caller_data(_):
            # An exclusive operation runs after the batch has been snapshotted.
            source["rows"][0]["items"].append(99)

        def extend(args):
            args["items"].append(args["extra"])
            return args["items"]

        registry = {"change": Operation(change_caller_data),
                    "seed": Operation(lambda args: args, pure=True),
                    "extend": Operation(extend, pure=True)}
        ref = Ref("source", ("rows", 0, "items"))
        jobs = [Job("change", "change"), Job("source", "seed", source),
                Job("a", "extend", {"extra": 2}, bindings={"items": ref}),
                Job("b", "extend", {"extra": 3}, bindings={"items": ref}),
                Job("c", "extend", {"extra": 2}, bindings={"items": ref})]
        self.check_batch(jobs, registry,
                         [None, {"rows": [{"items": [1]}]}, [1, 2], [1, 3], [1, 2]], 4)
        self.assertEqual(source, {"rows": [{"items": [1, 99]}]})

    def test_invalid_outcome_is_shared_only_for_identical_inputs(self):
        def transform(args):
            return [float("nan")] if type(args["x"]) is int else "valid"

        jobs = [Job(str(i), "transform", {"x": x}) for i, x in enumerate([0, 0.0, 0])]
        registry = {"transform": Operation(transform, pure=True)}
        for workers in (1, 4):
            with self.subTest(workers=workers):
                batch = dispatch(jobs, registry, workers=workers)
                self.assertEqual((batch.executed, batch.reused, batch.skipped), (2, 1, 0))
                self.assertEqual([(r.value, r.error) for r in batch.results],
                                 [(None, "invalid_result"), ("valid", None),
                                  (None, "invalid_result")])

    def test_barriers_split_reuse(self):
        jobs = [Job(str(i), name) for i, name in enumerate(
            ["work", "work", "gate", "work", "work", "gate", "work", "work"])]
        for exclusive in (False, True):
            with self.subTest(exclusive=exclusive):
                registry = {
                    "work": Operation(lambda args: "data", pure=True),
                    "gate": Operation(lambda args: "gate", pure=exclusive, exclusive=exclusive),
                }
                expected = ["gate" if j.name == "gate" else "data" for j in jobs]
                self.check_batch(jobs, registry, expected, 5, prioritize=True)

    def test_batches_and_names_are_independent(self):
        calls = []

        def echo(args):
            calls.append(True)
            return "same"

        # Even aliases of one Operation have different registry identities.
        operation = Operation(echo, pure=True)
        registry = {"left": operation, "right": operation}
        jobs = [Job("a", "left"), Job("b", "right"), Job("c", "left")]
        for n, scope in enumerate((Scope(), Scope(), Scope(environment="alternate")), 1):
            self.check_batch(jobs, registry, ["same"] * 3, 2, workers=1, scope=scope)
            self.assertEqual(len(calls), n * 2)

    def test_reuse_switches(self):
        jobs = [Job(str(i), name) for i, name in enumerate(["on", "off", "on", "off"])]
        calls = []
        registry = {name: Operation(lambda args, tag=name: calls.append(tag), pure=True,
                                    reuse=(name == "on")) for name in ("on", "off")}
        for enabled in (True, False):
            with self.subTest(deduplicate=enabled):
                calls.clear()
                self.check_batch(jobs, registry, [None] * 4, 3 if enabled else 4,
                                 deduplicate=enabled, workers=1)
                self.assertCountEqual(calls, ["on", "off", "off"] + ([] if enabled else ["on"]))


if __name__ == "__main__":
    unittest.main()
