"""Boundary, order, eviction and state tests independent of the sample scans."""

from random import Random

from experiment import Direct, Memo, breaks, compose, path, stock


class IndexedOnly(tuple):
    """Reject bulk copies, iteration, comparisons and source hashing."""

    def __getitem__(self, index):
        assert type(index) is int
        return super().__getitem__(index)

    def __iter__(self):
        raise AssertionError("bulk traversal")

    def __eq__(self, other):
        raise AssertionError("source comparison")

    __hash__ = None


def oracle(kind, request):
    # No block summaries. Execute the logical stream one event at a time.
    state, spans = request
    total = x = y = 0
    dx, dy = 1, 0
    for (data, _), lo, hi in spans:
        for i in range(lo, hi):
            op = data[i]
            if kind == "path":
                if op == 1:
                    dx, dy = -dy, dx
                elif op == -1:
                    dx, dy = dy, -dx
                else:
                    x, y = x + dx, y + dy
            elif kind == "text":
                total += int(op in (10, 13)) - int(op == 10 and state == 1)
                state = int(op == 13)
            else:
                total += max(0, -op - state)
                state = min(100, max(0, op + state))
    if kind == "path":
        direction = ((1, 0), (0, 1), (-1, 0), (0, -1)).index((dx, dy))
        return 0, (x, y, direction)
    return state, total


def differential(seed, kind, args, alphabet, states):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    direct = Direct(*args)
    memo = Memo(*args, lanes=2, width=4, page=3)
    sources = [memo.source(tuple(alphabet[pick(len(alphabet))] for _ in range(27)))
               for _ in range(6)]
    saved = []
    for j in range(140):
        pieces = []
        for _ in range(pick(8)):
            lo = pick(28)
            pieces.append((sources[pick(6)], lo, lo + pick(28 - lo)))
        if pieces:
            pieces.append(pieces[0])
        for spans in (tuple(pieces), tuple(reversed(pieces)), tuple(pieces)):
            req = (states[pick(len(states))], spans)
            answer = oracle(kind, req)
            assert direct.apply(req) == answer
            result = memo.apply(req)
            assert result == answer
            if j % 19 == 0:
                saved.append((result, answer))
            assert sum(len(l.rows) for l in memo.lanes) <= 8
    assert memo.c.hits and memo.c.evicts
    del memo
    assert all(old == expected for old, expected in saved)


def boundaries():
    # Distinct state and order contexts, including identical end states.
    for args, kind, data, initial in (
        ((breaks,), "text", (13, 10, 13, 13, 10, 97) * 3, 1),
        ((stock,), "stock", (-140, 160, -4, 10, -8, -4) * 3, 40),
        ((path, (0, 0, 0), compose), "path", (1, 0, -1, 0, 0, 1) * 3, 0),
    ):
        for page in (1, 4):
            machine = Memo(*args, lanes=1, width=3, page=page)
            src = machine.source(data)
            for i in range(len(data) + 1):
                for j in range(i, len(data) + 1):
                    piece = (src, i, j)
                    req = initial, (piece, (src, 0, i), piece, (src, j, len(data)))
                    expected = oracle(kind, req)
                    for _ in range(3):
                        assert machine.apply(req) == expected


def admission():
    m = Memo(stock, lanes=1, width=4, page=4)
    src = m.source(IndexedOnly((1,) * 256))
    m.apply((0, ((src, 0, 256),)))
    assert (m.c.calls, m.c.probes, m.c.allocated) == (1, 0, 0)
    m.apply((0, ((src, 7, 13),)))
    assert m.c.allocated == 1
    assert m.apply((0, ((src, 7, 13),))) == (6, 0)
    assert m.c.hits == 1
    for _ in range(200):
        other = m.source((-1,) * 16)
        assert m.apply((0, ((other, 0, 16),))) == (0, 16)
    assert m.apply((0, ((src, 7, 13),))) == (6, 0)
    assert m.c.hits == 2 and m.c.evicts == 0
    # The active owner gets one reprieve. Further pressure can still replace it.
    for _ in range(2):
        assert m.apply((0, ((other, 0, 16),))) == (0, 16)
    assert m.c.reprieves == m.c.evicts == 1


def main():
    boundaries()
    admission()
    for seed in (1, 2):
        differential(seed, "text", (breaks,), (13, 10, 97), (0, 1))
        differential(seed, "stock", (stock,), (30, -29, 5, -90), (0, 50, 100))
        differential(seed, "path", (path, (0, 0, 0), compose), (0, 1, 0, -1), (0,))
    print("All independent checks passed.")


if __name__ == "__main__":
    main()
