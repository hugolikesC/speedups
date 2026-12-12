"""Check the live board against recursive requests and independent bit strings."""

from workload import cases, special


class _Memo:
    """Fresh for each page, so no invalidation logic is shared with the board."""

    def __init__(self, state, compute):
        self.state = state
        self.compute = compute
        self.answers = {}
        self.depth = {}
        self.calls = 0

    def read(self, slot):
        assert type(slot) is int and 0 <= slot < 208
        return self.state[slot]

    def ask(self, q):
        assert type(q) is int and 0 <= q < 725
        self.calls += 1
        if q not in self.answers:
            height = 1

            def child(p):
                nonlocal height
                assert p < q
                value = self.ask(p)
                height = max(height, 1 + self.depth[p])
                return value

            value = self.compute(q, self.read, child)
            assert type(value) is int and 0 <= value <= 512
            self.answers[q] = value
            self.depth[q] = height
        return self.answers[q]


def _all(state):
    # Rebuild the entire report from strings of individual machine flags.
    flags = [f"{mask:08b}" for mask in state[:192]]
    plans = []
    for i in range(128):
        pairs = zip(flags[i % 64], flags[64 + i])
        plans.append("".join(min(a, b) for a, b in pairs))
    live = []
    for site, shift in enumerate(state[192:]):
        start = site * 4
        options = plans[start:start + 4], plans[64 + start:68 + start]
        live.extend(["00000000"] * 4 if shift is None else options[shift])
    masks = [int(s, 2) for s in plans + live]
    bits = list(map(int, "".join(live)))
    sites = [sum(bits[i:i + 32]) for i in range(0, 512, 32)]
    regions = [sum(bits[i:i + 128]) for i in range(0, 512, 128)]
    return tuple(masks + bits + sites + regions + [sum(bits)])


def _validate(state):
    assert len(state) == 208
    assert all(type(v) is int and 0 <= v <= 255 for v in state[:192])
    assert all(v is None or (type(v) is int and v in (0, 1)) for v in state[192:])


def _check(seed):
    samples = cases(seed)
    assert type(samples) is dict and set(samples) == {"factory-availability"}
    sample = samples["factory-availability"]
    assert type(sample) is tuple
    initial, count, compute, frames = sample
    assert type(initial) is tuple and type(count) is int and count == 725
    assert type(frames) is list and len(frames) == 120
    _validate(initial)
    state = list(initial)
    current = special(initial, count, compute)
    idle = special(initial, count, compute)
    saved, patch = [], {}
    covered = set()
    requests = reached = calls = deepest = 0

    for frame in frames:
        assert type(frame) is tuple
        edits, ids = frame
        assert type(edits) is dict and type(ids) is tuple and len(ids) <= 200
        for slot, value in edits.items():
            assert type(slot) is int and 0 <= slot < len(initial)
            state[slot] = value
        _validate(state)
        memo = _Memo(state, compute)
        expected = tuple(memo.ask(q) for q in ids)
        report = _all(state)
        assert all(v == report[q] for q, v in memo.answers.items())
        patch.update(edits)
        result = current.apply(patch, ids)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == expected and patch == edits
        saved.append((result, expected))
        patch.clear()
        covered.update(ids)
        requests += len(ids)
        reached += len(memo.answers)
        calls += memo.calls
        deepest = max(deepest, max(memo.depth.values(), default=0))

    assert covered == set(range(count))
    assert 2000 <= requests <= 20000 and reached <= 80000 and deepest <= 24
    for board, data in ((current, state), (idle, initial)):
        report = _all(data)
        for start in range(0, count, 200):
            ids = tuple(range(start, min(start + 200, count)))
            assert board.apply({}, ids) == report[start:start + 200]
    assert all(result == expected for result, expected in saved)
    assert cases(seed) == samples
    print(f"seed {seed}  requests {requests}  reached {reached}  calls {calls}  depth {deepest}")
    return compute


def _edges(compute):
    initial = (255,) * 128 + (0,) * 80
    board = special(initial, 725, compute)
    assert board.apply({}, (724,)) == (512,)
    ids = (191, *range(696, 704), 719, 723, 724, 191)
    for mask in (128, 1, *range(256)):
        bits = tuple(map(int, f"{mask:08b}"))
        n = sum(bits)
        assert board.apply({63: mask}, ids) == (mask, *bits, 24 + n, 120 + n, 504 + n, mask)

    # Close a site, revise both plans between polls, then reopen on nights.
    assert board.apply({192: None}, ()) == ()
    assert board.apply({64: 0, 128: 1, 129: 128, 130: 240, 131: 3}, ()) == ()
    assert board.apply({}, (128, 64, 0, 704, 724)) == (0, 1, 0, 0, 480)
    edits = {192: 1, 0: 255, 1: 1, 2: 48, 3: 2, 128: 129}
    ids = (724, 128, 129, 130, 131, 192, 199, 704, 724)
    assert board.apply(edits, ids) == (485, 129, 0, 48, 2, 1, 1, 5, 485)
    assert board.apply({192: 0, 64: 255}, (704,)) == (12,)


if __name__ == "__main__":
    for test_seed in (1, 2):
        _edges(_check(test_seed))
    print("all masks and shift changes passed")
