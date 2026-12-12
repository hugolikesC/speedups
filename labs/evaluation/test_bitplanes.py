"""Differential tests for packed agreement and reusable cohort masks."""
from array import array
from itertools import product
from random import Random
import unittest

if __package__:
    from .bitplanes import PackedScores, agreement_counts
else:
    from bitplanes import PackedScores, agreement_counts


def scalar(reference, columns, flags):
    total = sum(flags)
    return {key: (sum(a == b for a, b, keep in zip(reference, values, flags, strict=True)
                      if keep), total)
            for key, values in columns.items()}


def packed(flags):
    return sum(1 << i for i, flag in enumerate(flags) if flag)


class PackedTests(unittest.TestCase):
    def test_ternary_exhaustive(self):
        columns = {i: bytes(x) for i, x in enumerate(product(range(3), repeat=3))}
        for reference in columns.values():
            data = PackedScores(reference, columns, choices=3)
            for flags in product((0, 1), repeat=3):
                self.assertEqual(data.counts(packed(flags)), scalar(reference, columns, flags))

    def test_every_byte_and_position(self):
        # This includes XOR values with high bits set and adjacent equal bytes.
        base = bytes(range(256))
        columns = {j: base[j:]+base[:j] for j in (0, 1, 127, 128, 255)}
        data = PackedScores(base, columns, choices=256)
        self.assertEqual(data.agreement_mask(0), (1 << 256)-1)
        for j in list(columns)[1:]:
            self.assertEqual(data.agreement_mask(j), 0)
        for j in range(256):
            flags = bytearray(256)
            flags[j] = 1
            self.assertEqual(data.mask(flags), 1 << j)

    def test_random_lengths_and_alphabets(self):
        rng = Random(201034)
        lengths = (0, 1, 2, 7, 8, 9, 15, 16, 17, 29, 30, 31, 63, 64, 65, 1021)
        for k in (1, 2, 3, 4, 5, 6, 7, 8, 9, 16, 127, 128, 129, 255, 256, 257, 65537):
            for n in lengths:
                def make():
                    seq = [rng.randrange(k) for _ in range(n)]
                    return bytes(seq) if k < 257 else seq

                ref = make()
                cols = {1: make(), 3: ref, "third": make()}
                table = PackedScores(ref, cols, choices=k)
                self.assertEqual(len(table), n)
                self.assertEqual(table.all_mask, (1 << n)-1)
                expected = scalar(ref, cols, [True]*n)
                self.assertEqual(table.counts(), expected)
                self.assertEqual(agreement_counts(ref, cols, choices=k), expected)
                for key, column in cols.items():
                    self.assertEqual(table.agreement_mask(key),
                                     packed(a == b for a, b in zip(ref, column, strict=True)))
                a = [rng.randrange(2) for _ in range(n)]
                b = [rng.randrange(2) for _ in range(n)]
                groups = {"all": None, 0: 0, "a": table.mask(iter(a)), "b": table.mask(bytes(b))}
                self.assertEqual(groups["a"], packed(a))
                self.assertEqual(groups["b"], packed(b))
                report = table.report(groups, where=groups["a"])
                self.assertEqual(list(report), list(groups))
                self.assertEqual(list(report["all"]), list(cols))
                self.assertEqual(report["all"], scalar(ref, cols, a))
                self.assertEqual(report["a"], report["all"])
                self.assertEqual(report[0], scalar(ref, cols, [0]*n))
                self.assertEqual(report["b"], scalar(ref, cols, [x and y for x, y in zip(a,b)]))

    def test_compose_and_snapshot(self):
        ref = bytearray([1, 0, 0, 1, 2])
        first = bytearray([1, 2, 0, 0, 2])
        second = bytearray([2, 0, 0, 1, 1])
        cols = {"left": first, "right": second}
        obj = PackedScores(ref, cols)
        left = obj.agreement_mask("left")
        right = obj.correct_mask("right")
        self.assertEqual(left, 0b10101)
        self.assertEqual(right, 0b01110)
        self.assertEqual(obj.agreement_masks, {"left": left, "right": right})
        with self.assertRaises(TypeError):
            obj.agreement_masks["right"] = 0
        expected = {"both": {"left": (1, 1), "right": (1, 1)},
                    "left alone": {"left": (2, 2), "right": (0, 2)},
                    "neither": {"left": (0, 0), "right": (0, 0)}}
        groups = {"both": left & right, "left alone": left & ~right,
                  "neither": obj.all_mask ^ (left | right)}
        result = obj.report(groups)
        self.assertEqual(result, expected)
        ref.clear()
        first.clear()
        second.clear()
        cols.clear()
        result["both"]["right"] = (0, 0)
        self.assertEqual(obj.report(groups), expected)
        with self.assertRaises(KeyError):
            obj.agreement_mask("absent")

    def test_labels_and_iterables(self):
        obj = PackedScores("RGBW", {"series": iter("RWGW")}, choices="RGBW")
        self.assertEqual(obj.counts(), {"series": (2, 4)})
        labels = [("cohort", i) for i in range(400)]
        obj = PackedScores(iter(labels), {"flip": reversed(labels), "same": labels}, choices=labels)
        self.assertEqual(obj.counts(), {"flip": (0, 400), "same": (400, 400)})
        obj = PackedScores(array('H', [0, 1, 1]), {"bits": (0, 0, 1)}, choices=2)
        self.assertEqual(obj.counts(), {"bits": (2, 3)})
        obj = PackedScores([0, 1 << 900], {"huge": [0, 1]}, choices=1 << 1000)
        self.assertEqual(obj.counts(), {"huge": (1, 2)})

    def test_hashable_names_need_no_printable_representation(self):
        class Opaque:
            def __repr__(self):
                raise RuntimeError("cannot format this name")

        name = Opaque()
        columns = {name: [1, 1], 10**5000: [0, 1]}
        for k in (2, 12, 300):
            expected = {name: (1, 2), 10**5000: (2, 2)}
            self.assertEqual(PackedScores([0, 1], columns, choices=k).counts(), expected)
            self.assertEqual(agreement_counts([0, 1], columns, choices=k), expected)
            for build in (PackedScores, agreement_counts):
                with self.assertRaises(ValueError):
                    build([0], {name: [k]}, choices=k)
                with self.assertRaisesRegex(ValueError, "column 'west'"):
                    build([0], {"west": [k]}, choices=k)

    def test_no_rows_or_columns(self):
        obj = PackedScores([], {"empty": []})
        self.assertEqual(obj.all_mask, 0)
        self.assertEqual(obj.counts(), {"empty": (0, 0)})
        self.assertEqual(obj.mask([]), 0)
        self.assertEqual(obj.report({}), {})
        self.assertEqual(PackedScores([3, 0], {}).report({"sample": 1}), {"sample": {}})

    def test_bad_categories_and_length(self):
        for k in (0, -1, True, [], "ABA", [float('nan')]):
            with self.assertRaises(ValueError):
                PackedScores([], {}, choices=k)
        for k in (1, 2, 3, 4, 7, 128, 129, 255, 256, 257, 10000):
            for value in (-1, k, k+1, 0.5, None):
                with self.assertRaises(ValueError):
                    PackedScores([value], {}, choices=k)
                with self.assertRaises(ValueError):
                    PackedScores([0], {"bad": [value]}, choices=k)
        for column in ([1], [1, 2, 3], b"\x01\xff", (v for v in [0]), 2):
            with self.assertRaises(ValueError):
                PackedScores([0, 1], {"bad": column})
        with self.assertRaises(ValueError):
            PackedScores("AX", {}, choices="ABC")
        with self.assertRaises(TypeError):
            PackedScores([], [])

    def test_binary_parser_rejects_every_invalid_byte(self):
        obj = PackedScores(bytes(3), {})
        for invalid in range(2, 256):
            for pos in range(3):
                flags = bytearray([1, 0, 1])
                flags[pos] = invalid
                with self.assertRaises(ValueError):
                    obj.mask(flags)
        # A long valid binary input must not hit decimal parser limits.
        big = PackedScores(bytes(10001), {})
        self.assertEqual(big.mask(bytes([1])*10001), big.all_mask)

    def test_one_shot_labels_and_invalid_codes(self):
        self.assertEqual(agreement_counts('egg', {'data': 'gem'}, choices='egm'), {'data': (0, 3)})
        self.assertEqual(agreement_counts('abc', {1: 'aad'}, choices=iter('abcdefghi')), {1: (1, 3)})
        for k in range(1, 9):
            for code in range(k, 256):
                bad = bytes((0, code))
                with self.assertRaises(ValueError):
                    agreement_counts(bad, {}, choices=k)
                with self.assertRaises(ValueError):
                    agreement_counts(b'\0\0', {0: bad}, choices=k)
        with self.assertRaises(ValueError):
            agreement_counts('egg', {'unknown': 'eggZ'}, choices='eg')
        with self.assertRaises(ValueError):
            agreement_counts([0], {'different': []})
        with self.assertRaises(TypeError):
            agreement_counts([0], [])

    def test_mask_validation(self):
        obj = PackedScores([0, 1, 2], {"same": [0, 1, 2]})
        for flags in ([1], [1]*4, [1, 0, 2], [0, 0, -1], 3):
            with self.assertRaises(ValueError):
                obj.mask(flags)
        for invalid in (-1, 8, 1 << 1024):
            with self.assertRaises(ValueError):
                obj.counts(invalid)
            with self.assertRaises(ValueError):
                obj.report({"bad": invalid}, where=0)
            with self.assertRaises(ValueError):
                obj.report({}, where=invalid)
        with self.assertRaises(TypeError):
            obj.counts(1.0)
        with self.assertRaises(TypeError):
            obj.report([])


if __name__ == "__main__":
    unittest.main(verbosity=2)
