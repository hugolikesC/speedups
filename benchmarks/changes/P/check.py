"""Check the generators and compare every quote with an independent search."""
from collections import Counter
import unittest

if __package__:
    from .cases import cases, dock_quote, stock_quote
else:
    from cases import cases, dock_quote, stock_quote


def stock_search(line, state):
    """Try quantities from largest to smallest, then apply the tie rules."""
    site, sku = line.split("/")
    need = state["target/" + line] - state["local/" + line]
    if need <= 0:
        return 0
    items = sku, state.get("alt/" + sku)
    for quantity in range(need, 0, -1):
        for item in items:
            if item is None:
                continue
            keep = 0 if "urgent/" + line in state else state["reserve/" + item]
            for depot in state["route/" + site]:
                if (state["cap/" + depot] >= quantity and
                        state[f"stock/{depot}/{item}"] >= quantity + keep):
                    return f"{depot}/{item}/{quantity}"
    return None


def dock_search(key, state):
    """Visit times before doors and inspect each occupied slot separately."""
    site, chilled, start, length, slack = state[key]
    for t in range(start, start + slack + 1):
        for door in ((2, 3) if chilled else (0, 1, 2)):
            mask = state[f"busy/{site}/{door}"]
            if type(mask) is int and all((mask >> i) % 2 == 0 for i in range(t, t + length)):
                return f"{site}/{door}@{t}"
    return None


class Checks(unittest.TestCase):
    def test_streams(self):
        specs = {
            "p-stock": (stock_search, {26: 96, 1: 1040}),
            "p-booking": (dock_search, {48: 4, 1: 1728}),
        }
        for seed in (0, 31, 2**70 + 17):
            streams = list(cases(seed))
            self.assertEqual([s[0] for s in streams], list(specs))
            for name, evaluate, initial, frames in streams:
                search, frequencies = specs[name]
                self.assertIs(type(frames), list)
                self.assertIs(type(initial), dict)
                self.assertTrue(all(type(k) is str and type(v) in (str, bytes, int)
                                    for k, v in initial.items()))
                state, counts, owners = initial, Counter(), {}
                traces = set()
                for delta, requests in frames:
                    self.assertIs(type(delta), dict)
                    self.assertIs(type(requests), list)
                    self.assertTrue(all(type(k) is str and (v is None or type(v) in (str, bytes, int))
                                        for k, v in delta.items()))
                    state = {k: v for k, v in (state | delta).items() if v is not None}
                    counts.update(requests)
                    if name == "p-booking":
                        live = {k for k in state if k.startswith(("quote/", "pending/"))}
                        self.assertEqual(live, set(requests))
                    for request in requests:
                        self.assertIs(type(request), str)
                        if name == "p-booking":
                            job = state[request]
                            self.assertIs(type(job), bytes)
                            self.assertEqual(owners.setdefault(job, request), request)
                            self.assertLessEqual(sum(job[2:]), 48)
                        trace = []

                        def read(key):
                            self.assertIs(type(key), str)
                            value = state.get(key)
                            trace.append((key, value))
                            return value

                        expected = search(request, state)
                        answer = evaluate(request, read)
                        self.assertIs(type(answer), type(expected))
                        self.assertEqual(answer, expected)
                        traces.add((request, tuple(trace)))
                        replay = evaluate(request, dict(trace).__getitem__)
                        self.assertIs(type(replay), type(answer))
                        self.assertEqual(replay, answer)
                self.assertEqual(Counter(counts.values()), frequencies)
                self.assertGreaterEqual(len(traces), len(counts))
                if name == "p-booking":
                    versions = Counter(owners.values())
                    self.assertEqual(Counter(versions.values()), {1: 1728, 4: 4})
                    self.assertGreaterEqual(len(traces), len(owners))
                if seed == 0:
                    print(f"{name} seed 0, {len(traces)} distinct traces in {counts.total()} calls")
            self.assertEqual(streams, list(cases(seed)))

    def test_stock_ties_and_urgency(self):
        state = {"target/s/x": 7, "local/s/x": 0, "route/s": "BA", "alt/x": "y",
                 "reserve/x": 2, "reserve/y": 0, "cap/A": 10, "cap/B": 10,
                 "stock/B/x": 8, "stock/A/x": 9, "stock/B/y": 7}
        self.assertEqual(stock_quote("s/x", state.get), "A/x/7")
        state["stock/A/x"] = 8
        self.assertEqual(stock_quote("s/x", state.get), "B/y/7")
        del state["alt/x"]
        self.assertEqual(stock_quote("s/x", state.get), "B/x/6")
        state["urgent/s/x"] = 1
        self.assertEqual(stock_quote("s/x", state.get), "B/x/7")

    def test_doors_and_closures(self):
        state = {"job": bytes((0, 0, 12, 2, 3)), "doors/0/0": bytes((0, 1, 2)),
                 "busy/0/0": 3 << 12, "busy/0/1": 1 << 12, "busy/0/2": 1 << 12}
        self.assertEqual(dock_quote("job", state.get), "0/1@13")
        state["busy/0/1"] = "maintenance"
        self.assertEqual(dock_quote("job", state.get), "0/2@13")
        state["busy/0/1"] = 0
        self.assertEqual(dock_quote("job", state.get), "0/1@12")
        del state["job"]
        self.assertIsNone(dock_quote("job", state.get))


if __name__ == "__main__":
    unittest.main()
