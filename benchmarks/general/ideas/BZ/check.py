"""Check functional equivalence, reuse decisions and the probe bound."""

from itertools import product

from experiment import Direct, Reuse, panel


def follow(read):
    path = [0]
    for _ in range(8):
        nxt = read(path[-1])
        if not nxt:
            break
        path.append(nxt)
    return tuple(path)


def trace(cells):
    order = {}

    def read(i):
        order[i] = None
        return cells[i]

    return follow(read), tuple(order)


def exhaustive():
    writes = tuple(product(range(3), repeat=2))
    count = 0
    for initial in product(range(3), repeat=3):
        original, order = trace(initial)
        for size in range(4):
            for batch in product(writes, repeat=size):
                store = Reuse(initial, [follow])
                first = store.pull(0)
                final = list(initial)
                for i, value in batch:
                    store.put(i, value)
                    final[i] = value
                answer, current = trace(final)
                assert store.pull(0) == answer and first == original
                k = len(order)
                d = len({i for i, _ in batch})
                j = next((p for p, i in enumerate(order, 1)
                          if initial[i] != final[i]), k+1)
                w = store.work
                assert w.hits == int(j > k)
                assert max(w.recent, w.prior) <= min(k, d, j, len(current))
                assert w.recent <= w.stamps <= w.recent+1
                assert w.shared <= w.recent and w.moves == size
                if d <= 1:
                    assert w.prior == 0
                count += 1
    return count


def mixed(mode):
    funcs = (follow, lambda get: (), lambda get: (get(2), get(2), get(3)))
    a = Direct([1, 2, 3, 0], funcs)
    b = Reuse(a.cells, funcs, mode)
    retained = []
    for step in range(96):
        i = step % 4
        old = a.cells[i]
        for x in ((step // 4) % 4, old if step % 3 == 0 else (step+1) % 4):
            a.put(i, x)
            b.put(i, x)
        for q in (0, 1, 2, 0) if step % 5 == 0 else (step % 3,):
            result, expected = b.pull(q), a.pull(q)
            assert type(result) is tuple and result == expected
            retained.append((result, expected))
            live = sum(len(e.trace) for e in b.cache if e is not None)
            assert live == b.work.added - b.work.dropped
            assert len(b.latest) <= 4
    return retained


def rollback():
    data = [1] * 129
    store = Reuse(data, [panel])
    assert store.pull(0) == 128
    for i in range(129):
        store.put(i, -(2**63))
        store.put(i, 2**63 - 1)
        store.put(i, 1)
    assert store.pull(0) == 128
    assert store.work.hits == 1 and store.work.shared == 129
    store.put(0, 0)
    assert store.pull(0) == 0
    assert store.work.dropped == 129
    for i in range(1, 129):
        store.put(i, -i)
    assert store.pull(0) == 0 and store.work.hits == 2


if __name__ == "__main__":
    count = exhaustive()
    for variant in ("old", "recent", "race", "guard"):
        assert all(answer == truth for answer, truth in mixed(variant))
    rollback()
    print(count, "exhaustive batches passed, plus mixed pulls and restored writes")
