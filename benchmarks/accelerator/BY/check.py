"""Bounded checks of the park forecasts, including stale and reordered cards."""

from workload import cases, label, post, score, special


def number(value):
    return type(value) is int and abs(value) < 2**63


def fields(pairs):
    assert type(pairs) is tuple and len(pairs) <= 128
    names = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 32
        assert all(c.isalnum() or c == '_' for c in name) and name not in names
        assert number(value) and value >= 0
        names.add(name)
    return names


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    names = fields(initial)
    required = {f'{key}_{i}' for key in ('capacity', 'queue', 'arrivals')
                for i in range(24)} | {f'load_{i}' for i in range(6)}
    assert names == required and 1 <= len(names) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert fields(changes) <= names
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert all(number(item) and 0 <= item < 192 for item in items)
        total += len(items)
    assert 1024 <= total <= 24000
    assert len(repr(payload).encode('ascii')) <= 1 << 20
    return total


def independent(item, state):
    # Simulate five-minute changes and count whole and partial service periods.
    ride, steps = divmod(item, 8)
    service = state[f'capacity_{ride}']
    if service == 0:
        return -1, -1
    people = state[f'queue_{ride}']
    flow, remainder = divmod(state[f'arrivals_{ride}'] * state[f'load_{ride // 4}'], 100)
    if remainder >= 50:
        flow += 1
    for _ in range(steps):
        people = max(0, people + flow - service)
    periods, left = divmod(people, service)
    seconds, fraction = divmod(300 * left, service)
    return (300 * periods + seconds + int(fraction != 0),
            5 * min(24, periods + int(left != 0)))


def reference(payload):
    initial, frames = payload
    state = dict(initial)
    result = []
    for changes, items in frames:
        state.update(changes)
        answer = []
        for item in items:
            seconds = score(item, state.__getitem__)
            displayed = post(seconds)
            assert number(seconds) and number(displayed)
            assert (seconds, displayed) == independent(item, state)
            answer.append(displayed)
        result.append(tuple(answer))
    return tuple(result)


def compare(payload):
    total = validate(payload)
    expected = reference(payload)
    actual = special(payload)
    assert type(actual) is tuple and len(actual) == len(payload[1])
    for j, frame in enumerate(actual):
        assert type(frame) is tuple and all(map(number, frame))
        assert frame == expected[j], j
    assert len(repr(actual).encode('ascii')) <= 1 << 20
    assert special((payload[0][::-1], payload[1])) == expected
    return actual, expected, total


def base():
    values = {f'load_{area}': 100 for area in range(6)}
    for ride in range(24):
        values[f'capacity_{ride}'] = 10
        values[f'arrivals_{ride}'] = 10
        values[f'queue_{ride}'] = 0
    return values


def example():
    values = base()
    values.update(queue_0=11, arrivals_0=7, arrivals_1=15, queue_4=30, capacity_23=0)
    a = (0, 1, 3, 4, 8, 10, 15, 32)
    b = (32, 0, 0, 1, 191, 10, 15, 8)
    cases_and_answers = (
        ((), a, (10, 5, 5, 0, 0, 5, 20, 15)),
        ((('capacity_0', 0),), a, (-1, -1, -1, -1, 0, 5, 20, 15)),
        ((('queue_0', 20), ('arrivals_0', 5)), b, (15, -1, -1, -1, -1, 5, 20, 0)),
        ((('capacity_0', 10), ('load_0', 150)), b, (15, 10, 10, 10, -1, 15, 50, 0)),
        ((), a, (10, 10, 10, 10, 0, 15, 50, 15)),
        ((('queue_0', 1000), ('arrivals_1', 0)), a, (120, 120, 120, 120, 0, 0, 0, 15)),
        ((('queue_0', 999),), a, (120, 120, 120, 120, 0, 0, 0, 15)),
        ((('queue_4', 1), ('load_0', 100), ('capacity_0', 10)), b,
         (5, 120, 120, 120, -1, 0, 0, 0)),
    )
    # Repeat short requests to exercise duplicate positions within the budget.
    frames = tuple((changes, cards * (16 + j % 2))
                   for j, (changes, cards, _) in enumerate(cases_and_answers))
    expected = tuple(reply * (16 + j % 2)
                     for j, (_, _, reply) in enumerate(cases_and_answers))
    test = compare((tuple(values.items()), frames))
    assert test[0] == expected
    return test


def boundaries():
    values = base()
    frames = []
    # Cross each band on both sides, including a service rate above 300.
    for ride in range(24):
        rate = (1, 10, 37, 601)[ride % 4]
        values[f'capacity_{ride}'] = values[f'arrivals_{ride}'] = rate
    for j, (periods, offset) in enumerate(((0, 1), (0, 0), (1, -1), (1, 0), (1, 1),
                                           (23, -1), (23, 0), (23, 1), (24, 0), (24, 1))):
        changes = tuple((f'queue_{ride}', periods * values[f'capacity_{ride}'] + offset)
                        for ride in range(24))
        cards = tuple(range(192)) if j % 2 else tuple(reversed(range(192)))
        frames.append((changes, cards))
    frames.append(((('capacity_0', 0),), (0,) * 2048))
    frames.append(((('capacity_0', 1), ('queue_0', 1)), (0,) * 8))
    return compare((tuple(values.items()), tuple(frames)))


def dependencies():
    state = base()

    def reads(item):
        log = []

        def read(field):
            log.append(field)
            return state[field]

        score(item, read)
        return set(log)

    assert reads(0) == {'capacity_0', 'queue_0'}
    assert reads(7) == {'capacity_0', 'queue_0', 'arrivals_0', 'load_0'}
    state['arrivals_0'] = 0
    assert reads(7) == {'capacity_0', 'queue_0', 'arrivals_0'}
    state['capacity_0'] = 0
    assert reads(7) == {'capacity_0'}


def main():
    name = label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in ' -' for c in name)
    dependencies()
    saved = [example(), boundaries()]
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('ordinary', 'adverse')
        assert jobs == cases(seed) and label() == name
        assert jobs['ordinary'] != jobs['adverse']
        for kind, payload in jobs.items():
            result, expected, total = compare(payload)
            saved.append((result, expected, total))
            if kind in previous:
                earlier, old_reply = previous[kind]
                assert payload[0] != earlier[0] and payload[1] != earlier[1]
                assert result != old_reply
            previous[kind] = payload, result
            prefix = payload[0], payload[1][:8]
            assert special(prefix) == expected[:8]
            print(seed, kind, len(result), 'frames,', total, 'cards,',
                  sum(a != b for a, b in zip(result, result[1:])), 'changed replies')
        assert jobs == cases(seed)
    for actual, expected, _ in saved:
        assert actual == expected
    print('PASS full replies, retained values, prefixes and dependency checks')


if __name__ == '__main__':
    main()
