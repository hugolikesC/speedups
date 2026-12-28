"""Independent whole-frame checks for the pantry shortlist."""

import re

import workload


# Ingredient slots and single-portion weights for the direct calculation.
_GROUPS = (
    (("rice", 75), ("bulgur", 70), ("noodles", 90),
     ("quinoa", 70), ("barley", 80), ("couscous", 65)),
    (("beans", 120), ("tofu", 100), ("chickpeas", 110),
     ("lentils", 90), ("edamame", 85), ("cheese", 60)),
    (("carrot", 70), ("spinach", 50), ("red_pepper", 90),
     ("cabbage", 75), ("cucumber", 80), ("corn", 60)),
    (("tahini", 20), ("salsa", 45), ("yogurt", 40),
     ("pesto", 20), ("dressing", 25), ("hummus", 40)),
)


def integer(value):
    return type(value) is int and abs(value) < 2**63


def fields(pairs):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, amount = pair
        assert type(name) is str and re.fullmatch(r'[A-Za-z0-9_]{1,32}', name)
        assert name not in seen and integer(amount) and amount >= 0
        seen.add(name)
    return seen


def ingredients(item):
    assert integer(item) and 0 < item < 2**24
    result = []
    for group in _GROUPS:
        slot = item % 64
        index = (1, 2, 4, 8, 16, 32).index(slot)
        result.append(group[index])
        item //= 64
    return result


def verify(payload, title, hand=None):
    assert type(payload) is tuple and len(payload) == 2
    assert len(repr(payload).encode('ascii')) <= 2**20
    initial, frames = payload
    names = fields(initial)
    assert 1 <= len(initial) <= 128
    assert names == {name for group in _GROUPS for name, _ in group}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    want = workload.k()
    assert integer(want) and want == 8
    pantry = dict(initial)
    expected = []
    total = repeated = mentions = changed_scores = changed_posts = 0
    previous_items = ()
    for changes, items in frames:
        touched = fields(changes)
        assert touched <= names
        pantry.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= want <= min(len(items), 256)
        total += len(items)
        repeated += len(items) - len(set(items))
        raw, display = [], []
        same = items == previous_items
        for item in items:
            recipe = ingredients(item)
            grams = [pantry[field] for field, _ in recipe]
            units = [amount for _, amount in recipe]
            direct = workload.score(item, pantry.__getitem__)
            value = workload.post(direct)
            assert integer(direct) and integer(value)
            assert direct == min(g * 100 // u for g, u in zip(grams, units))
            assert value == min([4] + [g // u for g, u in zip(grams, units)])
            raw.append(direct)
            display.append(value)
            if same and any(field in touched for field, _ in recipe):
                mentions += 1
        if same:
            changed_scores += sum(a != b for a, b in zip(raw, prior_raw))
            changed_posts += sum(a != b for a, b in zip(display, prior_display))
        previous_items, prior_raw, prior_display = items, raw, display
        ordered = sorted(range(len(items)), key=lambda j: (-display[j], j))
        expected.append(tuple(ordered[:want]))
    assert 1024 <= total <= 24000

    expected = tuple(expected)
    if hand is not None:
        assert expected == hand, expected
    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode('ascii')) <= 2**20
    for pos, reply in enumerate(result):
        assert type(reply) is tuple and len(reply) == len(set(reply)) == want
        assert all(integer(j) and 0 <= j < len(frames[pos][1]) for j in reply)
        assert reply == expected[pos], (title, pos, reply, expected[pos])
    copied = tuple((tuple(reversed(edits)), tuple(list(items))) for edits, items in frames)
    assert workload.special((initial[::-1], copied)) == expected
    assert result == expected
    changes_in_order = sum(a != b for a, b in zip(expected, expected[1:]))
    print(title, 'frames', len(frames), 'items', total, 'repeats', repeated,
          'ordered reply changes', changes_in_order, 'same-list affected positions',
          mentions, 'score changes', changed_scores, 'display changes', changed_posts)
    return result, expected


def hand_checked():
    # A, B and C differ only by grain. The remaining cards need absent barley.
    weights = {'rice': 150, 'bulgur': 210, 'noodles': 90, 'beans': 600,
               'carrot': 420, 'tahini': 120}
    initial = tuple((name, weights.get(name, 0)) for group in _GROUPS for name, _ in group)
    common = (1 << 6) | (1 << 12) | (1 << 18)
    a, b, c, blank = (common + grain for grain in (1, 2, 4, 16))
    cards = (a, b, a, c, b, a, c, b, a, c) + (blank,) * 118
    batches = ((), (('rice', 224),), (('rice', 225),), (('noodles', 450),),
               (('beans', 0),), (('beans', 360),),
               (('rice', 0), ('noodles', 0), ('beans', 600)), (('bulgur', 100),))
    frames = tuple((batch, cards) for batch in batches) + (((), cards[:8][::-1]),)
    first = (1, 4, 7, 0, 2, 5, 8, 3)
    tied = tuple(range(8))
    late = (1, 4, 7, 0, 2, 3, 5, 6)
    expected = (first, first, (0, 1, 2, 4, 5, 7, 8, 3), (3, 6, 9, 0, 1, 2, 4, 5),
                tied, tied, late, late, (0, 3, 6, 1, 2, 4, 5, 7))
    verify((initial, frames), 'hand', expected)


def late_winners():
    # Two four-portion bowls near the end outrank the first eight passing
    # positions at three portions. Other frames exercise the reverse order.
    initial = tuple((name, 6 * unit) for group in _GROUPS for name, unit in group)
    sides = (1 << 7) | (1 << 13) | (1 << 19)
    cards = (sides | 1,) * 2046 + (sides | 2,) * 2
    frames = (
        ((('rice', 225),), cards),
        ((('bulgur', 210),), cards),
        ((('rice', 300),), cards),
        ((('bulgur', 280),), cards),
        ((('spinach', 0),), cards),
        ((('rice', 0), ('spinach', 200)), cards),
        ((('bulgur', 0),), cards),
        ((), cards[::-1]),
    )
    top = (2046, 2047, 0, 1, 2, 3, 4, 5)
    order = tuple(range(8))
    verify((initial, frames), 'late', (top, order, order, order, order, top, order, order))


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch(r'[A-Za-z0-9 -]{1,60}', name)
    first = {}
    saved = []
    for seed in (1, 2):
        streams = workload.cases(seed)
        assert type(streams) is dict and tuple(streams) == ('ordinary', 'adverse')
        assert streams == workload.cases(seed)
        for kind, payload in streams.items():
            actual, expected = verify(payload, f'{seed} {kind}')
            saved.append((actual, expected))
            if seed == 1:
                first[kind] = payload, expected
            else:
                old, replies = first[kind]
                assert old != payload and replies != expected
        assert streams == workload.cases(seed)
    hand_checked()
    late_winners()
    assert all(actual == expected for actual, expected in saved)
    print('PASS full rankings, exact types, fresh jobs and retained answers')


if __name__ == '__main__':
    main()
