"""Small independent consumers and lane-recycling regressions."""

from experiment import Masks, Memo, Pull, Push


def render(read, root):
    return '|'.join(read(i) or '?' for i in read(root))


def bill(read, root):
    return sum(qty * (read(item) or 0) for item, qty in read(root))


def blur(read, root):
    pixels = [read(root + d) for d in (-16, -1, 0, 1, 16)]
    return sum(v or 0 for v in pixels) // 5


def compare(compute, initial, changes):
    for index in (Pull, Push, Masks):
        data = initial.copy()
        memo = Memo(data.get, compute, index)
        saved = []
        for batch in [(), *changes]:
            for key, value in batch:
                if value is None:
                    data.pop(key, None)
                else:
                    data[key] = value
                memo.changed(key)
            for _ in range(4):
                wanted = compute(data.get, 100)
                result = memo.ask(100)
                assert result == wanted
                saved.append((result, wanted))
        assert memo.c['hits']
        del memo
        assert all(result == wanted for result, wanted in saved)


def recycle():
    # Invalidate a lane, leave the owner untouched, then reuse its bit.
    data = {k: k for k in range(80)}
    memo = Memo(data.get, lambda read, k: read(k))
    for k in range(4):
        for _ in range(3):
            assert memo.ask(k) == k
    del data[0]
    memo.changed(0)
    for k in range(5, 80, 4):
        for _ in range(3):
            assert memo.ask(k) == k
    assert memo.c['sweeps'] and memo.ask(0) is None
    assert memo.ask(0) is None and memo.ask(0) is None
    data[0] = -1
    memo.changed(0)
    assert memo.ask(0) == -1


def main():
    compare(render, {100: (2, 1, 2), 1: 'a'},
            [((2, 'b'),), ((100, (1, 2)),), ((2, None),), ((2, 'c'),)])
    # Move a product, rewrite the line that refers to it and reuse its old ID.
    compare(bill, {100: ((1, 2), (3, 1)), 1: 4, 3: 5},
            [((1, None), (7, 4), (100, ((7, 2), (3, 1)))),
             ((1, 70),), ((7, 8),), ((3, None),)])
    compare(blur, {99: 40, 101: 30},
            [((100, 100),), ((84, 20), (116, 5)), ((99, None),)])
    recycle()
    print('ok')


if __name__ == '__main__':
    main()
