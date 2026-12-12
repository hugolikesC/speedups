"""Independent full sort and result-order checks for the CPU benchmark."""
from unittest import TestCase

from . import Request, Result, cpu


class Ranking(TestCase):
    def test_full_sort(self):
        batch = cpu.requests()
        self.assertEqual(batch, tuple(Request("lookup", i) for i in range(4)) * 12)
        self.assertIsNot(batch[0], batch[4])
        self.assertEqual(len(cpu._ROWS), 1024)
        expected = []
        for key, target in enumerate(cpu._TARGETS):
            def distance(i):
                return sum(w * abs(x-y)
                           for w, x, y in zip((1, 2, 4), cpu._ROWS[i], target))

            # Stable sorting the ordered IDs breaks ties by ascending ID.
            rows = sorted(range(len(cpu._ROWS)), key=distance)[:8]
            expected.append(Result("lookup", key, ",".join(map(str, rows))))
        self.assertEqual(tuple(map(cpu.call, batch)), tuple(expected) * 12)
        self.assertEqual(len({result.value for result in expected}), 4)

    def test_domain(self):
        for request in (Request("count", 0), Request("lookup", 4)):
            with self.assertRaises(ValueError):
                cpu.call(request)
