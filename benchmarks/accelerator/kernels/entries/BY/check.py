"""Differential and boundary tests for the streaming integer pipeline."""

from random import Random

import kernel


def _direct(score, post, fields, items, k):
    if fields is None:
        vector = tuple(post(score(x)) for x in items)
    else:
        vector = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return vector
    return tuple(sorted(range(len(items)), key=lambda i: (-vector[i], i))[:k])


def run(score, post, initial, k, capacity, frames, saved):
    fields = None if initial is None else dict(initial)
    supplied = None if initial is None else dict(initial)
    stream = kernel.make(score, post, supplied, k, capacity)
    assert supplied == fields
    if supplied is not None:
        supplied.clear()
    outputs = []
    for items, changes in frames:
        before = list(items), changes.copy()
        if fields is not None:
            fields.update(changes)
        expected = _direct(score, post, fields, items, k)
        actual = stream.apply(items, changes)
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == expected, (capacity, k, items, changes, actual, expected)
        assert before == (list(items), changes)
        saved.append((actual, expected, len(items)))
        outputs.append(actual)
    return outputs


def hand(saved):
    def choose(x, read):
        if x == 7:
            return read('right') if read('switch') else read('left')
        return x

    initial = {'left': 12, 'right': 12, 'switch': 0}
    items = (7, 20, 7, -1, 10)
    updates = ({}, {'switch': 1}, {'right': 19}, {'right': 30},
               {'left': -20, 'switch': 0}, {'right': 990}, {'switch': 1})
    frames = [(items, change) for change in updates]
    expected = [(1, 2, 1, -1, 1)] * 3 + [(3, 2, 3, -1, 1)] + [
        (-2, 2, -2, -1, 1)] * 2 + [(99, 2, 99, -1, 1)]
    ranks = [(1, 0, 2)] * 3 + [(0, 2, 1)] + [(1, 4, 3)] * 2 + [(0, 2, 1)]
    for cap in (0, 1, 4, 5):
        for k, wanted in ((None, expected), (3, ranks)):
            actual = run(choose, lambda n: n // 10, initial, k, cap, frames, saved)
            assert actual == wanted

    huge = 1 << 247
    empty_fields = [((), {}), ((-huge,), {}), ((huge, -huge, 0, -huge), {}),
                    ((0,), {}), ((), {})]
    run(lambda x, read: x, abs, {}, None, 1, empty_fields, saved)


def sparse(saved):
    # Adjacent and distant duplicate positions, below-band exceptions and
    # transitions between a sparse repair, full sorting and a constant result.
    order = tuple(range(93)) + (1, 1, 2)
    swap = order[13:] + order[:13]
    big = 1 << 225
    state = {str(i): 0 for i in range(93)}
    commands = [
        (order, {}), (swap, {}), (order, {}),
        (order, {'1': big}), (order, {'1': 0}),
        (order, {'0': -big, '92': big}), (order, {'50': big}),
        (order, {'92': big + 1}), (order, {'0': 0, '92': 0, '50': 0}),
        (order, {'5': -big, '27': -big}), (swap, {}), (order, {}),
        (order, {'5': 0, '27': 0, '9': big, '11': big, '14': -big}),
        (order, {'2': big}), (order, {str(i): 9 for i in range(93)}),
        (order, {'48': 70}), (order, {'48': 72}), (order, {'48': 8}),
        (swap, {'3': -big, '21': big, '55': big}), (order, {}),
    ]
    for cap, k in ((96, 80), (96, 96), (95, 96), (0, 80), (1, 5)):
        run(lambda x, read: read(str(x)), lambda n: n // 8, state, k, cap,
            commands, saved)


def shifting_plateau(seed, saved):
    rnd = Random(seed)
    items = tuple(range(95)) + (0,)
    fields = {str(i): 0 for i in range(98)}
    fields['level'] = 0
    frames = []
    for j in range(36):
        if j % 9 == 4:
            items = items[7:] + items[:7]
        if j % 9 == 7:
            request = items + (96, 97)
        else:
            request = items
        if j % 5 == 0:
            changes = {str(i): 0 for i in range(98)}
        elif j % 5 == 3:
            changes = {'level': rnd.randrange(-100, 100) * 4}
        else:
            changes = {str(rnd.randrange(95)): rnd.choice((-20, -9, 9, 20))}
        frames.append((request, changes))
    run(lambda x, read: read(str(x)) + read('level'), lambda n: n // 4,
        fields, 91, 96, frames, saved)


def randomized(seed, saved):
    rnd = Random(seed)
    pick = rnd.randrange
    huge = 1 << 191
    keys = tuple(range(-13, 16)) + (-huge, huge, huge + 1)
    names = tuple('abcdefg')

    def watch(x, read):
        route = x % 6
        if route == 0:
            return x
        tag = read(names[route])
        if route == 1:
            return tag + read('b') - x
        if tag & 1:
            return read('a') * x + read(names[(tag + x) % 7])
        return x + read('g') - tag

    def plain(x):
        return x * (x + 7)

    def post(n):
        return n // 17

    for watched in (False, True):
        for k in (None, 1, 4, 17):
            frames = []
            fields = {name: pick(11) - 5 for name in names}
            initial = fields.copy() if watched else None
            low = k or 0
            items = ()
            for j in range(30):
                if not j or j % 5 == 0:
                    items = tuple(rnd.choice(keys) for _ in range(pick(low, 45)))
                elif j % 5 == 3:
                    items = items[::-1]
                elif j % 5 == 4:
                    items = items[:low] + tuple(rnd.choice(keys) for _ in range(pick(17)))
                if k is None and j in (0, 17):
                    items = ()
                edits = {}
                if watched:
                    if j % 7 == 0:
                        edits = {f: rnd.choice((huge, -huge, pick(11))) for f in names}
                    elif j % 7 == 1:
                        name = rnd.choice(names)
                        edits[name] = fields[name]
                    elif j % 7 != 2:
                        for _ in range(1 + pick(3)):
                            edits[rnd.choice(names)] = pick(25) - 12
                    fields.update(edits)
                frames.append((items, edits))
            for cap in (0, 1, 9, 44, huge):
                run(watch if watched else plain, post, initial, k, cap, frames, saved)


def main():
    saved = []
    hand(saved)
    sparse(saved)
    for seed in (1, 2):
        shifting_plateau(seed, saved)
        randomized(seed, saved)
    for actual, expected, _ in saved:
        assert actual == expected
    assert len(saved) == 2633 and sum(n for _, _, n in saved) < 80000


if __name__ == '__main__':
    main()
