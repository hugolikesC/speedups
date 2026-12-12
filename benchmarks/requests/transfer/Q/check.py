"""Check the specialist against independent, on-demand evaluation of each page."""
import re

from workload import cases, special


def _require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def _scalar(x):
    return (x is None or (type(x) is int and -10**18 <= x <= 10**18)
            or (type(x) in (bytes, str) and len(x) <= 2048))


def _index(i, limit):
    return type(i) is int and 0 <= i < limit


def _typed(items):
    # Compare types first so mixed bytes and str remain safe under -bb.
    return tuple((type(x), x) for x in items)


def _changes(edits):
    return _typed(edits), _typed(edits.values())


class _Page:
    def __init__(self, inputs, compute):
        self.inputs = inputs
        self.compute = compute
        self.memo = {}

    def read(self, i):
        _require(_index(i, len(self.inputs)), "invalid input read")
        return self.inputs[i]

    def answer(self, q, depth=1):
        _require(depth <= 24, "nested calls exceed 24")
        if q in self.memo:
            result, height = self.memo[q]
            # A previously shallow request may now occur inside a longer chain.
            _require(depth - 1 + height <= 24, "cached path exceeds 24")
            return result, height
        height = 1

        def ask(child):
            nonlocal height
            _require(_index(child, q), "invalid child question")
            result, below = self.answer(child, depth + 1)
            height = max(height, 1 + below)
            return result

        value = self.compute(q, self.read, ask)
        _require(_scalar(value), "invalid computed scalar")
        self.memo[q] = value, height
        return value, height


def _validate(sample, study):
    _require(type(sample) is tuple and len(sample) == 4, "invalid sample")
    initial, count, compute, frames = sample
    _require(type(initial) is tuple and all(map(_scalar, initial)), "invalid inputs")
    _require(type(count) is int and count >= 0 and callable(compute), "invalid questions")
    _require(type(frames) is list, "expected a frame list")
    total = 0
    for frame in frames:
        _require(type(frame) is tuple and len(frame) == 2, "invalid frame")
        edits, requests = frame
        _require(type(edits) is dict and all(_index(i, len(initial)) and _scalar(v)
                 for i, v in edits.items()), "invalid edits")
        _require(type(requests) is tuple and all(_index(q, count) for q in requests),
                 "invalid requests")
        _require(not study or len(requests) <= 200, "too many requests in a frame")
        total += len(requests)
    if study:
        _require(60 <= len(initial) <= 800 and 150 <= count <= 2000, "workload dimensions")
        _require(60 <= len(frames) <= 160 and 2000 <= total <= 20_000, "workload demand")
    return total


def _signature(sample):
    initial, count, _, frames = sample
    return _typed(initial), count, tuple((_changes(d), qs) for d, qs in frames)


def replay(sample, *, study=True, stats=None):
    """Check all replies and return ordered reference tuples. Use study=False for short tests."""
    total = _validate(sample, study)
    initial, count, compute, frames = sample
    before = _signature(sample)
    engine = special(initial, count, compute)
    inputs, changes = list(initial), {}
    answers, held = [], []
    pairs = max_depth = 0
    for t, (edits, requests) in enumerate(frames):
        for i, value in edits.items():
            inputs[i] = value
        page = _Page(inputs, compute)
        expected = tuple(page.answer(q)[0] for q in requests)
        pairs += len(page.memo)
        max_depth = max(max_depth, max((h for _, h in page.memo.values()), default=0))
        _require(not study or pairs <= 80_000, "too many distinct frame-question pairs")

        # Reuse the caller's dictionary, including after an empty request.
        changes.update(edits)
        reply = engine.apply(changes, requests)
        _require(_changes(changes) == _changes(edits), f"edits changed at frame {t}")
        changes.clear()
        _require(type(reply) is tuple and _typed(reply) == _typed(expected),
                 f"wrong specialist answer at frame {t}")
        answers.append(expected)
        held.append(reply)
    _require(_signature(sample) == before, "sample changed")
    _require(all(_typed(a) == _typed(b) for a, b in zip(held, answers)), "retained reply changed")
    if stats is not None:
        stats.update(requests=total, pairs=pairs, max_depth=max_depth)
    return answers


def _all_slots(sample):
    """Exercise even the questions bypassed by hot or unavailable outlets."""
    initial, count, compute, frames = sample
    _require((len(initial), count, len(frames)) == (168, 252, 120), "rack dimensions")
    engine = special(initial, count, compute)
    # The study's first scan replaces all slots. Independently request the
    # original stored values before that replacement.
    initial_page = _Page(initial, compute)
    ids = (0, 12, 84, 156, 228, 240)
    _require(engine.apply({}, ids) == tuple(initial_page.answer(q)[0] for q in ids),
             "initial readings lost")
    previous = list(initial)
    changed = 0
    for tick, (edits, _) in enumerate(frames):
        _require(len(edits) == 168, "incomplete sensor sweep")
        raw = [edits[i] for i in range(168)]
        _require(all(v is None or type(v) is int and -5000 <= v <= 10000 for v in raw),
                 "invalid temperature")
        changed += sum(x != y for x, y in zip(raw, previous))
        previous = raw
        page = _Page(raw, compute)
        expected = tuple(page.answer(i)[0] for i in range(count))
        # Reverse update and request order. The second page uses no further edits.
        high = engine.apply(dict(reversed(edits.items())), tuple(range(251, 125, -1)))
        low = engine.apply({}, tuple(range(125, -1, -1)))
        _require(type(high) is tuple and _typed(high) == _typed(expected[251:125:-1]),
                 f"upper slots at {tick}")
        _require(type(low) is tuple and _typed(low) == _typed(expected[125::-1]),
                 f"lower slots at {tick}")

        # Verify the selection rule and the physical meaning of each block.
        selected = tuple(a if a is not None else b for a, b in zip(raw[:84], raw[84:]))
        _require(expected[:84] == selected, "incorrect redundant reading")
        for rack in range(12):
            ref = selected[rack]
            flags, valid = [], []
            for i in range(6 * rack, 6 * rack + 6):
                t = selected[12 + i]
                delta = expected[84 + i]
                if t is None or ref is None:
                    _require(delta is None, "rise without two readings")
                else:
                    _require(delta + ref == t, "incorrect temperature difference")
                if t is not None:
                    valid.append(t)
                if t is None:
                    state = "missing"
                elif t >= 4000:
                    state = "hot"
                elif ref is None:
                    state = "no-inlet"
                else:
                    state = "high-rise" if t >= ref + 1300 else "ok"
                _require(expected[156 + i] == state, "classification error")
                flags.append(state)
            _require(expected[228 + rack] == (sorted(valid)[-1] if valid else None), "rack peak")
            _require(expected[240 + rack] == 6 - flags.count("ok"), "exception count")
    return changed


def _partial(compute):
    # One rack at the threshold boundaries, including zero, inactive spare
    # changes, and failover to an equal reading followed by a different one.
    pages = [
        ({}, (240, 228, 156, 84, 12, 0)),
        ({0: 2700, 12: 3999, 13: 4000}, (156, 157, 84, 85, 228, 240)),
        ({0: 2699}, (156, 84, 156)),
        ({0: None}, (84, 156, 157, 240)),
        ({96: 3999, 84: 2800}, ()),
        ({12: None}, (12, 0, 84, 156)),
        ({96: 4100}, (156,)),
        ({0: 0, 12: 0, 13: -1}, (0, 12, 13, 84, 85, 156, 157, 228, 240)),
        ({84: -5000, 96: 10000}, ()),
        ({0: None, 12: None}, (84, 156, 157, 240, 228)),
        ({0: -1000, 12: -200, 13: -300}, (228, 84, 85, 240)),
    ]
    replies = replay(((None,) * 168, 252, compute, pages), study=False)
    _require(replies == [
        (6, None, "missing", None, None, None),
        ("ok", "hot", 1299, 1300, 4000, 5),
        ("high-rise", 1300, "high-rise"),
        (None, "no-inlet", "hot", 6),
        (), (3999, 2800, 1199, "ok"), ("hot",),
        (0, 0, -1, 0, -1, "ok", "ok", 0, 4),
        (), (15000, "hot", "high-rise", 6, 10000),
        (-200, 800, 700, 4),
    ], "sparse updates or boundaries")


def _run(seed):
    batch = cases(seed)
    _require(type(batch) is dict and len(batch) == 1, "expected one scenario")
    name, sample = next(iter(batch.items()))
    _require(type(name) is str and re.fullmatch(r"[a-z]+(?:-[a-z]+){1,2}", name),
             "expected two or three lowercase words")
    stats = {}
    answers = replay(sample, stats=stats)
    stats["changed_inputs"] = _all_slots(sample)
    _partial(sample[2])
    return name, _signature(sample), tuple(map(_typed, answers)), stats


def main():
    for seed in (1, 2):
        first = _run(seed)
        _require(first == _run(seed), f"seed {seed} failed to reproduce")
        print(first[0], "seed", seed, first[-1])


if __name__ == "__main__":
    main()
