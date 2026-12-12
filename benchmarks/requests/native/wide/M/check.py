"""Independent page replay plus source aliasing and late-demand checks."""

from workload import cases, special


class _Page:
    """A recursive memo with no state from any earlier page."""

    def __init__(self, state, compute):
        self.state, self.compute = state, compute
        self.answers = {}
        self.depth = {}
        self.reads = set()

    def read(self, i):
        assert type(i) is int and 0 <= i < 9792
        self.reads.add(i)
        return self.state[i]

    def ask(self, q):
        assert type(q) is int and 0 <= q < 4272
        if q not in self.answers:
            depth = 1

            def child(p):
                nonlocal depth
                assert p < q
                value = self.ask(p)
                depth = max(depth, 1 + self.depth[p])
                return value

            value = self.compute(q, self.read, child)
            if type(value) is int:
                assert 0 <= value <= 1024
            else:
                assert value is None or (type(value) is bytes and len(value) == 16)
            self.answers[q], self.depth[q] = value, depth
        return self.answers[q]


def _slot(i, value):
    assert type(i) is int and 0 <= i < 9792 and type(value) is int
    if i < 6144:
        assert 0 <= value <= 127
    else:
        field = (i - 6144) % 19
        assert 0 <= value < (384 if field < 16 else 256 if field < 18 else 16)


def _track(state, region, lane):
    # Index back into source steps individually, without rotating a bytes row.
    start = 6144 + 19 * region
    if not (state[start + 16] >> lane) & 1:
        return None
    takes = [state[start + lane]]
    if (state[start + 17] >> lane) & 1:
        takes.append(state[start + lane + 8])
    steps = [(i - state[start + 18]) % 16 for i in range(16)]
    return bytes(max(state[16 * c + j] for c in takes) for j in steps)


def _check(seed):
    streams = cases(seed)
    assert type(streams) is dict and set(streams) == {"arrangement-preview"}
    sample = streams["arrangement-preview"]
    assert type(sample) is tuple
    initial, count, compute, frames = sample
    assert type(initial) is tuple and len(initial) == 9792
    assert type(count) is int and count == 4272
    assert type(frames) is list and 64 <= len(frames) <= 160
    for i, value in enumerate(initial):
        _slot(i, value)
    editor = special(initial, count, compute)
    state = list(initial)
    seen, reads, last = set(), set(), {}
    retained, gaps = [], []
    reached = requests = depth = 0
    patch = {}

    for tick, frame in enumerate(frames):
        assert type(frame) is tuple
        edits, ids = frame
        assert type(edits) is dict and type(ids) is tuple and len(ids) <= 256
        for i, value in edits.items():
            _slot(i, value)
            state[i] = value
        memo = _Page(state, compute)
        expected = tuple(memo.ask(q) for q in ids)
        patch.update(edits)
        result = editor.apply(patch, ids)
        assert type(result) is tuple and result == expected, (seed, tick)
        assert all(type(x) is type(y) for x, y in zip(result, expected))
        assert patch == edits
        patch.clear()
        retained.append((result, expected))
        reached += len(memo.answers)
        requests += len(ids)
        depth = max(depth, max(memo.depth.values(), default=0))
        seen.update(memo.answers)
        reads.update(memo.reads)
        for q, answer in memo.answers.items():
            if 384 <= q < 4224 and (q - 384) % 20 < 8:
                assert answer == _track(state, *divmod(q - 384, 20))
                if q in last and last[q][1] is None and answer is not None:
                    gaps.append(tick - last[q][0])
                last[q] = tick, answer

    assert 1800 <= requests <= 20000 and reached <= 80000 and depth <= 24
    assert len(seen) == count and len(gaps) == 24 and min(gaps) >= 48
    assert all(x == y for x, y in retained) and streams == cases(seed)
    print(f"seed {seed}  requests {requests}  reached {reached}  depth {depth}"
          f"  inputs read {len(reads)}  reactivations {len(gaps)} after {min(gaps)} to {max(gaps)} pages")
    return compute


def _aliases(compute):
    # All lanes in two sections use clip 0 for both takes.
    initial = [0] * 9792
    initial[0], initial[17], initial[34] = 100, 80, 60
    for region in (0, 8):
        base = 6144 + 19 * region
        initial[base + 16:base + 18] = [255, 255]
    initial[6162] = 15
    ids = (4224, 4225, 4226, 4227, 384, 400, 401, 544, 4224)
    pages = [
        ({}, ids),
        ({6144: 1, 6161: 254, 0: 0}, ()),
        ({}, ids[::-1]),
        ({0: 91, 6160: 0}, ids),
        ({6152: 2, 34: 108, 17: 80}, ()),
        ({6160: 1, 6162: 0}, (384,)),
        ({6161: 255}, ids),
        ({6152: 1, 34: 0, 17: 123}, ids),
    ]
    for reverse in (False, True):
        state = initial.copy()
        editor = special(tuple(state), 4272, compute)
        for edits, requests in pages:
            for i, value in edits.items():
                state[i] = value
            ordered = dict(reversed(tuple(edits.items()))) if reverse else edits
            expected = _Page(state, compute)
            assert editor.apply(ordered, requests) == tuple(expected.ask(q) for q in requests)
        assert editor.apply({}, (384,)) == (bytes([0, 123]) + bytes(14),)


if __name__ == "__main__":
    for test_seed in (1, 2):
        _aliases(_check(test_seed))
    print("alias and edit order checks passed")
