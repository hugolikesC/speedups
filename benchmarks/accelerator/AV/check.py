"""Check full online results and the conditions for keeping an old shortlist."""

from itertools import product
import re

import workload


BENCH = ("A", "B", "C", "D")
PART = ("frame", "door", "drawer", "shelf")
CUTOFFS = (0, 10, 20, 30, 40, 50)


def number(x):
    return type(x) is int and abs(x) < 2**63


def fields(pairs):
    assert type(pairs) is tuple
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch("[A-Za-z0-9_]{1,32}", key)
        assert number(value)
        assert 0 <= value <= (3 if key.startswith("jig_") else 1440)
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def decode(item):
    due, rest = divmod(item, 2048)
    minutes, group = divmod(rest, 16)
    bench, part = divmod(group, 4)
    assert 0 <= due <= 1440 and 1 <= minutes <= 127
    return due, minutes, bench, part


def reference(item, state):
    due, minutes, bench, part = decode(item)
    setup = "fit_" + PART[part]
    ready = state["free_" + BENCH[bench]]
    mounted = state["jig_" + BENCH[bench]]
    if mounted != part:
        ready += state[setup]
    ready = max(ready, state["kit_" + PART[part]])
    late = ready + minutes - due
    return late, sum(late > cap for cap in CUTOFFS)


def verify(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    state = fields(initial)
    required = {"free_" + b for b in BENCH} | {"jig_" + b for b in BENCH}
    required |= {"fit_" + f for f in PART} | {"kit_" + f for f in PART}
    assert 1 <= len(state) <= 128 and set(state) == required
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    original = repr(payload)
    assert original.isascii() and len(original) <= 2**20
    k = workload.k()
    assert type(k) is int and 1 <= k <= 256
    answers = []
    seen = {}
    total = repeated = changed_but_same = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        edits = fields(changes)
        assert edits.keys() <= state.keys()
        state.update(edits)
        assert type(items) is tuple and max(8, k) <= len(items) <= 2048
        total += len(items)
        values = []
        for code in items:
            assert number(code)
            raw = workload.score(code, state.__getitem__)
            band = workload.post(raw)
            assert number(raw) and number(band)
            assert (raw, band) == reference(code, state)
            values.append(band)
        # Python's stable sort preserves input positions inside each tie.
        expected = tuple(sorted(range(len(items)), key=values.__getitem__, reverse=True)[:k])
        answers.append(expected)
        starts = workload._starts(state)
        if items in seen:
            repeated += 1
            previous, old_answer = seen[items]
            proof = workload._certificate(items, old_answer)
            assert workload._valid(starts, proof) == (expected == old_answer)
            changed_but_same += starts != previous and expected == old_answer
        seen[items] = starts, expected
    assert 1024 <= total <= 24000
    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(frames)
    assert repr(result).isascii() and len(repr(result)) <= 2**20
    for reply in result:
        assert type(reply) is tuple and len(reply) == k
        assert all(number(i) for i in reply)
    assert result == tuple(answers) and repr(payload) == original
    assert workload.special(payload) == result
    return result, (total, repeated, changed_but_same)


def example():
    initial = tuple(("free_" + b, 100) for b in BENCH)
    initial += tuple(("jig_" + b, 0) for b in BENCH)
    initial += tuple(("fit_" + f, 10) for f in PART)
    initial += tuple(("kit_" + f, 0) for f in PART)

    # Ten minutes per piece. Each pair below is (cart time, bench/fixture).
    jobs = ((59, 0), (60, 0), (100, 0), (110, 0), (59, 4), (100, 1),
            (88, 0), (69, 0), (59, 0), (110, 8), (98, 12), (100, 4))
    page = tuple(2048 * due + 160 + group for due, group in jobs)
    filler = 1440 * 2048 + 127 * 16 + 15
    frames = (((), page), ((("jig_A", 1),), page), ((("fit_door", 1),), page),
              ((("kit_frame", 170),), page), ((("kit_door", 175),), page),
              ((), page[::-1]), ((), (filler,) * 1024), ((), (filler,) * 8))
    answers, _ = verify((initial, frames))
    old = (0, 4, 8, 1, 7, 6, 5, 10)
    new = (0, 1, 4, 7, 8, 6, 2, 10)
    rush = (0, 1, 2, 3, 4, 6, 7, 8)
    assert answers == (old, new, new, rush) + (tuple(range(8)),) * 4
    state = dict(initial)
    trace = []

    def read(field):
        trace.append(field)
        return state[field]

    workload.score(page[0], read)
    assert "fit_frame" not in trace
    state["jig_A"] = 1
    workload.score(page[0], read)
    assert "fit_frame" in trace
    return page


def certificates(page):
    # Vary three effective start times independently across band edges.
    # The base panels below include every possible cutoff band.
    def rank(starts):
        bands = []
        for code in page:
            due, minutes, b, f = decode(code)
            delay = starts[b * 4 + f] + minutes - due
            bands.append(sum(delay > x for x in CUTOFFS))
        ids = tuple(sorted(range(len(page)), key=bands.__getitem__, reverse=True)[:8])
        return ids, bands[ids[-1]]

    proofs, cuts = [], set()
    for t in (90, 100, 110, 120, 130, 140, 150):
        answer, cut = rank((t,) * 16)
        cuts.add(cut)
        proofs.append((answer, workload._certificate(page, answer)))
    assert cuts == set(range(7))
    values = (0, 89, 90, 99, 100, 101, 110, 140, 175)
    for a, b, c in product(values, repeat=3):
        starts = [100] * 16
        starts[0], starts[1], starts[4] = a, b, c
        expected, _ = rank(starts)
        assert workload._shortlist(page, starts) == expected
        for answer, proof in proofs:
            assert workload._valid(starts, proof) == (expected == answer)


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch("[A-Za-z0-9 -]{1,60}", label)
    previous = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            assert previous.get(name) != payload
            previous[name] = payload
            replies, stats = verify(payload)
            assert len(set(replies)) > 1
            print(seed, name, len(replies), "frames, items/revisits/unchanged after shifts", stats)
    certificates(example())
    print("Passed direct ranking, manual example and certificate checks")


if __name__ == "__main__":
    main()
