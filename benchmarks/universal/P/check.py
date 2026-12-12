"""Verify the batch factories against direct, cached and independent results."""
import unittest

if __package__:
    from .cases import cases
else:
    from cases import cases


def _rounded(amount, divisor):
    whole, remainder = divmod(amount, divisor)
    return whole + (2 * remainder >= divisor)


def _bill(row):
    _, count, days, extra, tax = row
    if days == 0:
        return None
    monthly = sum(1200 if i < 10 else 950 if i < 50 else 800 for i in range(count))
    price = _rounded(monthly * days, 30) + extra * 3
    levy = _rounded(price * tax, 10000)
    return price, levy, price + levy


def _dock(row):
    ready, deadline, duration, openings = row
    for start in range(ready, deadline - duration + 1):
        if any(a <= start and start + duration <= b for a, b in openings):
            return start
    return None


def _card(row):
    code, title, count, mass, tags, status = row.decode("ascii").split("|")
    if status == "X":
        return None
    sku = "".join(c for c in code if c.isalnum()).upper().encode("ascii")
    title = " ".join(title.split()).lower().encode("ascii")
    labels = sorted(x.strip().lower().encode("ascii") for x in tags.split(","))
    return sku, title, int(count), int(count) * int(mass), tuple(labels)


class BatchTests(unittest.TestCase):
    def test_batches(self):
        fixtures = list(cases(2603))
        self.assertEqual([name for name, *_ in fixtures],
                         ["p-billing", "p-dock-slot", "p-stock-card"])
        for (name, fn, make, key), reference in zip(fixtures, (_bill, _dock, _card)):
            with self.subTest(name=name):
                a, b = make(), make()
                self.assertIs(type(a), list)
                self.assertEqual(a, b)
                self.assertIsNot(a, b)
                self.assertEqual(len({id(x) for x in a + b}), len(a) * 2)
                expected = [reference(x) for x in a]
                self.assertEqual([fn(x) for x in a], expected)
                cache, reused = {}, []
                for x in b:
                    k = x if key is None else key(x)
                    if k not in cache:
                        cache[k] = fn(x)
                    reused.append(cache[k])
                self.assertTrue(1 < len(cache) < len(a))
                self.assertEqual(reused, expected)
                self.assertEqual(a, make())
                self.assertEqual(b, a)

    def test_billing_rounding(self):
        _, charge, _, key = next(cases(2603))
        row = [3, 11, 30, 0, 500]
        self.assertEqual(charge(row), (12950, 648, 13598))
        self.assertEqual(key(row), key([27, *row[1:]]))
        self.assertEqual(charge([7, 51, 2, 0, 0]), (3387, 0, 3387))
        self.assertIsNone(charge([8, 1, 0, 0, 825]))


if __name__ == "__main__":
    unittest.main()
