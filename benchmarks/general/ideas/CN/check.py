"""Differential and transcript-count tests for queued observations."""

from itertools import product

from experiment import Work, adjacent, coalesce, direct, examples


def branch(m):
    choice = m[0]
    if not choice:
        return None
    return (m[choice], m[0], m[choice])


def verify(initial, queue, view):
    frozen = (initial.copy(), tuple(p.copy() for p in queue))
    expected = direct(initial, queue, view)
    assert adjacent(initial, queue, view) == expected
    assert coalesce(initial, queue, view) == expected

    # Independently enumerate all ordered read transcripts per block.
    distinct = set()

    class Log:
        def __getitem__(self, key):
            value = state[key]
            trace.append((key, value))
            return value

    state = initial.copy()
    for pos, patch in enumerate(queue):
        state.update(patch)
        trace = []
        view(Log())
        distinct.add((pos // 64, tuple(trace)))

    calls = 0

    def count(mapping):
        nonlocal calls
        calls += 1
        return view(mapping)

    assert coalesce(initial, queue, count, guard=False) == expected
    assert calls == len(distinct)
    assert (initial, tuple(queue)) == frozen


def main():
    for name, start, edits, task in examples():
        verify(start, edits, lambda m: task(m, Work()))
        if name in ("quote", "layout", "slots", "frontier"):
            state = start.copy()
            snapshots = set()
            for patch in edits:
                state.update(patch)
                snapshots.add(tuple(sorted(state.items())))
            assert len(snapshots) == len(edits)

    initial = {0: 0, 1: 5, 2: -2}
    options = ({}, {0: 0}, {0: 1}, {0: 2}, {1: -2}, {0: 1, 1: 5, 2: 0})
    for queue in product(options, repeat=4):
        verify(initial, queue, branch)
    for n in (0, 1, 7, 8, 63, 64, 65, 127, 128, 129):
        queue = [{0: i % 3, 1 + i % 2: i % 5 - 2} for i in range(n)]
        verify(initial, queue, branch)
        verify(initial, queue, lambda _: ())
        verify(initial, [{} for _ in range(n)], branch)

    # Every even answer in block one is known on the first call. Fallback must keep
    # these slots intact and still apply the price edit at position 32.
    queue = [{0: i if i % 2 else 0} for i in range(65)]
    queue[32][1] = 9
    queue[64] = {0: 65}

    def price(m):
        return (m[0], m[1]) if m[0] else None

    verify(initial, queue, price)
    work = Work()
    replies, state = coalesce(initial, queue, price, work)
    assert work.bypass == 26
    assert replies[31:34] == ((31, 5), None, (33, 9))
    assert replies[-1] == (65, 9) and state[1] == 9
    alternating = [{0: i % 2} for i in range(8)]
    assert coalesce({0: 0}, alternating, lambda m: m[0])[0] == (0, 1) * 4
    print("All queue and transcript checks passed.")


if __name__ == "__main__":
    main()
