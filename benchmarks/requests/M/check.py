"""Check both streams against independent whole-competition reconstructions."""

from heapq import nsmallest

from workload import cases


def _rounds(state):
    records = iter(zip(state[128::3], state[129::3], state[130::3]))
    field = list(range(128))
    winners, fixtures, results = [], [], []
    while len(field) > 1:
        advancing = []
        for a, b in zip(field[::2], field[1::2]):
            left, right, margin = next(records)
            labels = ("TBD" if i is None else state[i] for i in (a, b))
            fixtures.append(" v ".join(labels))
            winner = None
            if None not in (a, b, margin) and margin != 0 and (a, b) == (left, right):
                winner = (a, b)[int(margin < 0)]
            advancing.append(winner)
            results.append(None if winner is None else f"{state[winner]} by {abs(margin)}")
        winners.extend(advancing)
        field = advancing
    return winners + fixtures + results


def _lineups(state):
    raw, adjusted = [], []
    for i in range(96):
        trials = (state[96 + i], state[192 + i])
        best = min((t for t in trials if t is not None), default=None)
        raw.append(best)
        penalty = state[288 + i]
        adjusted.append(None if None in (best, penalty) else best + penalty)

    heats = []
    for start in range(0, 96, 8):
        eligible = [i for i in range(start, start + 8) if adjusted[i] is not None]
        # Stable selection keeps lower IDs first on ties.
        heats.append(bytes(nsmallest(2, eligible, key=adjusted.__getitem__)))
    seeds = bytes(sorted(b"".join(heats), key=adjusted.__getitem__))
    lane_seeds = (
        1, 6, 7, 12, 13, 18, 19, 24,
        2, 5, 8, 11, 14, 17, 20, 23,
        3, 4, 9, 10, 15, 16, 21, 22,
    )
    lanes = [seeds[j - 1] if j <= len(seeds) else None for j in lane_seeds]
    forecasts = [None if i is None else state[i] + (raw[i] - state[i]) // 3 for i in lanes]
    winners = []
    for start in (0, 8, 16):
        entries = [j for j in range(start, start + 8) if lanes[j] is not None]
        best_lane = min(entries, key=lambda j: (forecasts[j], lanes[j]), default=None)
        winners.append(None if best_lane is None else lanes[best_lane])
    return adjusted + heats + [seeds] + lanes + forecasts + winners


def _scalar(x):
    if type(x) is int:
        return -(10**18) <= x <= 10**18
    return x is None or (type(x) in (str, bytes) and len(x) <= 2048)


def _trace(state, compute, expected, requests):
    answers, parents, depth = [], [], []

    def read(i):
        assert type(i) is int and 0 <= i < len(state)
        return state[i]

    def ask(p):
        assert type(p) is int and 0 <= p < len(answers)
        dependencies.append(p)
        return answers[p]

    # Check even inactive questions. Then walk only the actual dependencies
    # backwards from this frame's demands to count per-frame memo entries.
    for q, want in enumerate(expected):
        dependencies = []
        got = compute(q, read, ask)
        assert _scalar(got) and type(got) is type(want) and got == want, (q, got, want)
        answers.append(got)
        parents.append(dependencies)
        depth.append(1 + max((depth[j] for j in dependencies), default=0))
    assert max(depth) <= 24
    reached = set(requests)
    for q in reversed(range(len(answers))):
        if q in reached:
            reached.update(parents[q])
    return reached, max(depth)


def _check(name, sample, reference):
    assert type(sample) is tuple
    initial, count, compute, frames = sample
    assert type(initial) is tuple and 60 <= len(initial) <= 800 and all(map(_scalar, initial))
    assert type(count) is int and 150 <= count <= 2000 and callable(compute)
    assert type(frames) is list and 60 <= len(frames) <= 160
    state = list(initial)
    queries = reached = deepest = switches = 0
    unchanged = overlap = 0
    previous_ids = set()
    prior = None
    for frame in frames:
        assert type(frame) is tuple
        edits, requests = frame
        assert type(edits) is dict and type(requests) is tuple and len(requests) <= 200
        for i, value in edits.items():
            assert type(i) is int and 0 <= i < len(state) and _scalar(value)
            state[i] = value
        assert all(type(q) is int and 0 <= q < count for q in requests)
        expected = reference(state)
        assert len(expected) == count
        active, depth = _trace(state, compute, expected, requests)
        queries += len(requests)
        reached += len(active)
        deepest = max(deepest, depth)
        if prior is not None:
            shared = previous_ids & active
            overlap += len(shared)
            unchanged += sum(prior[q] == expected[q] for q in shared)
        previous_ids = active
        if reference is _rounds:
            if not requests:
                assert expected[:64] != prior[:64]
                assert sum(v is not None for v in expected[:127]) < sum(
                    v is not None for v in prior[:127]
                )
                switches += 1
        elif prior is not None and expected[109:133] != prior[109:133]:
            switches += 1
        prior = expected

    assert 2000 <= queries <= 20000 and 12000 <= reached <= 120000
    if reference is _rounds:
        assert switches == 6 and prior[126] is not None
    else:
        assert switches >= 14
    print(f"{name}  frames {len(frames)}  requests {queries}  reached {reached}"
          f"  depth {deepest}  switches {switches}  unchanged {unchanged}/{overlap}")


def main():
    for seed in (1, 2):
        print(f"seed {seed}")
        streams = cases(seed)
        assert type(streams) is dict and set(streams) == {"cup-scoreboard", "meet-seeding"}
        _check("cup-scoreboard", streams["cup-scoreboard"], _rounds)
        _check("meet-seeding", streams["meet-seeding"], _lineups)
        assert cases(seed) == streams


if __name__ == "__main__":
    main()
