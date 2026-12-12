"""Validate both streams independently with exact arithmetic and small examples."""

from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
import unittest

if __package__:
    from .cases import cases
else:
    from cases import cases


def _journal(bill, state):
    # Rebuild the ideal shares as rational numbers. Allocate each spare cent
    # to the largest remaining shortfall, breaking ties alphabetically.
    amount = state[bill + "/cents"]
    if not amount:
        return ""
    if bill + "/direct" in state:
        return f"{state[bill + '/direct']}={amount}"
    prefix = "hours/" + state[bill + "/pool"] + "/"
    hours = {k[len(prefix):]: v for k, v in state.items() if k.startswith(prefix) and v > 0}
    if not hours:
        return f"HOLD={amount}"
    total = sum(hours.values())
    ideal = {c: Fraction(abs(amount) * h, total) for c, h in hours.items()}
    posted = {c: int(v) for c, v in ideal.items()}
    for _ in range(abs(amount) - sum(posted.values())):
        winner = max(sorted(hours), key=lambda c: ideal[c] - posted[c])
        posted[winner] += 1
    if amount < 0:
        posted = {c: -v for c, v in posted.items()}
    return ",".join(f"{c}={posted[c]}" for c in sorted(posted) if posted[c])


def _quote(order, state):
    # Independently recover lines from quantity keys, ignoring their order.
    prefix = order + "/P"
    lines = {k[len(order) + 1:]: v for k, v in state.items() if k.startswith(prefix)}
    if sorted(lines) != sorted(state[order + "/items"].split()):
        raise AssertionError("order manifest and quantities disagree")
    total = 0
    for sku, count in lines.items():
        base = state["list/" + sku]
        if state.get(order + "/trade"):
            base = state.get("trade/" + sku, base)
        rates = [base]
        if count >= 12 and "pack/" + sku in state:
            rates.append(state["pack/" + sku])
        total += min(rates) * count
    code = state.get(order + "/coupon")
    if code and total >= state["minimum/" + code]:
        discount = Decimal(total) * state["bps/" + code] / 10000
        total -= int(discount.to_integral_value(rounding=ROUND_HALF_UP))
    return total


class StreamChecks(unittest.TestCase):
    def test_generated(self):
        specs = [("d-cost-allocation", _journal, 25, 1050),
                 ("d-order-prices", _quote, 66, 912)]
        for seed in (23, 1039, 24019):
            streams = list(cases(seed))
            self.assertEqual([row[0] for row in streams], [s[0] for s in specs])
            for stream, (_, reference, size, count) in zip(streams, specs):
                name, evaluate, initial, frames = stream
                with self.subTest(seed=seed, name=name):
                    self.assertIs(type(initial), dict)
                    self.assertTrue(all(type(k) is str and type(v) in (str, int, bytes)
                                        for k, v in initial.items()))
                    self.assertIs(type(frames), list)
                    self.assertEqual(len(frames), size)
                    self.assertEqual(sum(len(ids) for _, ids in frames), count)
                    state = initial.copy()
                    previous = {}
                    deleted = rerouted = False
                    for delta, ids in frames:
                        self.assertIs(type(delta), dict)
                        self.assertIs(type(ids), list)
                        for k, v in delta.items():
                            self.assertIs(type(k), str)
                            if v is None:
                                deleted |= k in state
                                state.pop(k, None)
                            else:
                                self.assertIn(type(v), (str, int, bytes))
                                state[k] = v
                        for q in ids:
                            self.assertIs(type(q), str)
                            keys = set()

                            def read(key):
                                self.assertIs(type(key), str)
                                keys.add(key)
                                return state.get(key)

                            expected = reference(q, state)
                            actual = evaluate(q, read)
                            self.assertIs(type(actual), type(expected))
                            self.assertEqual(actual, expected)
                            rerouted |= q in previous and keys != previous[q]
                            previous[q] = keys
                    self.assertTrue(deleted)
                    self.assertTrue(rerouted)
            self.assertEqual(streams, list(cases(seed)))

    def test_rounding_and_credit(self):
        _, allocate, _, _ = next(cases(4))
        state = {"b/pool": "T", "b/cents": 5}
        self.assertEqual(allocate("b", state.get), "HOLD=5")
        state.update({"hours/T/" + c: 1 for c in ("OPS", "ENG", "ART")})
        self.assertEqual(allocate("b", state.get), "ART=2,ENG=2,OPS=1")
        state["b/cents"] = -5
        self.assertEqual(allocate("b", state.get), "ART=-2,ENG=-2,OPS=-1")
        state["b/direct"] = "QA"
        self.assertEqual(allocate("b", state.get), "QA=-5")
        del state["b/direct"]
        state["b/cents"] = 1
        self.assertEqual(allocate("b", state.get), "ART=1")
        state["b/cents"] = 0
        self.assertEqual(allocate("b", state.get), "")
        self.assertIsNone(allocate("unknown", state.get))

    def test_price_boundaries(self):
        _, price, _, _ = list(cases(4))[1]
        state = {"o/items": "A B", "o/A": 12, "o/B": 1, "o/trade": 1,
                 "list/A": 104, "trade/A": 95, "pack/A": 90, "list/B": 30,
                 "o/coupon": "C", "minimum/C": 1110, "bps/C": 500}
        # 1110 cents qualifies exactly. Its 55.5 cent discount rounds to 56.
        self.assertEqual(price("o", state.get), 1054)
        state["pack/A"] = 100  # The trade price is already better.
        self.assertEqual(price("o", state.get), 1111)
        state["pack/A"] = 90
        state["o/A"] = 11
        self.assertEqual(price("o", state.get), 1075)
        del state["trade/A"]
        self.assertEqual(price("o", state.get), 1115)
        del state["list/B"]
        self.assertIsNone(price("o", state.get))


if __name__ == "__main__":
    unittest.main()
