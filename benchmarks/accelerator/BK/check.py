"""Check full position rankings against fresh scores and a minute model."""

import re

import workload as app


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def pairs(entries, limits):
    assert type(entries) is tuple
    seen = set()
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 2
        field, value = entry
        assert type(field) is str and re.fullmatch('[A-Za-z0-9_]{1,32}', field)
        assert field in limits and field not in seen
        seen.add(field)
        integer(value)
        assert 0 <= value <= limits[field]
    return seen


def minutes(item, state):
    """Advance the physical queue one minute at a time."""
    ride, slot = divmod(item, 13)
    rate = state[f'rate_{ride}']
    if rate == 0:
        return -1
    line = state[f'line_{ride}']
    hold = state[f'hold_{ride}']
    incoming = state[f'joins_{ride}']
    wave = state[f'wave_{ride // 6}']
    for minute in range(1, slot * 5 + 1):
        line += incoming
        if minute > hold:
            line = max(0, line - rate)
        if minute == wave:
            line += state[f'extra_{ride // 6}']
    return 60 * max(0, hold - 5 * slot) - (-60 * line // rate)


def direct(payload):
    assert type(payload) is tuple and len(payload) == 2
    assert len(repr(payload).encode('ascii')) <= 2**20
    initial, frames = payload
    limits = {f'{name}_{i}': bound for name, n, bound in (
        ('rate', 18, 120), ('line', 18, 10000), ('hold', 18, 60),
        ('joins', 18, 120), ('wave', 3, 60), ('extra', 3, 1000)
    ) for i in range(n)}
    assert 1 <= len(initial) <= 128 and pairs(initial, limits) == limits.keys()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    state = dict(initial)
    total = 0
    replies = []
    layouts = set()
    views = set()
    clipped = {}
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        pairs(changes, limits)
        state.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= app.k() <= min(256, len(items))
        total += len(items)
        values = []
        for item in items:
            integer(item)
            assert 0 <= item < 234
            raw = app.score(item, state.__getitem__)
            integer(raw)
            assert raw == minutes(item, state)
            value = app.post(raw)
            integer(value)
            assert value == (-125 if raw < 0 else 5 * max(-24, -raw // 300))
            values.append(value)
        order = sorted(range(len(items)), key=lambda pos: (-values[pos], pos))
        winners = tuple(order[:app.k()])
        replies.append(winners)
        layouts.add(items)
        views.add(tuple(values))
        floor = values[winners[-1]]
        key = tuple(v if v >= floor else None for v in values)
        assert clipped.setdefault(key, winners) == winners
    assert 1024 <= total <= 24000
    return tuple(replies), (total, len(layouts), len(views), len(clipped))


def verify(payload):
    wanted, counts = direct(payload)
    got = app.special(payload)
    assert type(got) is tuple and len(got) == len(wanted)
    assert len(repr(got).encode('ascii')) <= 2**20
    for answer, (_, items) in zip(got, payload[1]):
        assert type(answer) is tuple and len(answer) == len(set(answer)) == app.k()
        for pos in answer:
            integer(pos)
            assert 0 <= pos < len(items)
    assert got == wanted
    return got, counts


def edges():
    assert tuple(map(app.post, (-1, 0, 1, 299, 300, 301, 7199, 7200, 7201))) == (
        -125, 0, -5, -5, -5, -10, -120, -120, -120)
    state = {f'{kind}_{r}': 0 for r in range(18)
             for kind in ('rate', 'line', 'hold', 'joins')}
    for zone in range(3):
        state[f'wave_{zone}'] = state[f'extra_{zone}'] = 0
    state.update(rate_0=10, line_0=100, wave_0=15, extra_0=60)
    assert app.score(13, {'rate_1': 0}.__getitem__) == -1
    assert app.score(0, {'rate_0': 10, 'line_0': 100, 'hold_0': 0}.__getitem__) == 600
    assert tuple(app.score(i, state.__getitem__) for i in range(6)) == (
        600, 300, 0, 360, 60, 0)
    small = (0, 1, 2, 3, 4, 5, 2, 13, 14, 0, 26, 27)
    tied = (13,) + (2,) * 11
    codes = tuple(range(234))
    frames = (
        ((), small),
        ((('rate_0', 0),), small),
        ((('rate_0', 10),), tied),
        ((('rate_1', 120), ('line_1', 1)), tied),
        ((('line_1', 0),), tied),
        ((('hold_0', 60), ('wave_0', 17), ('joins_0', 120)), codes),
        ((('line_1', 10000), ('rate_1', 1)), codes[::-1]),
        ((('wave_0', 60), ('extra_0', 1000)), codes),
        ((('wave_0', 1), ('hold_0', 0), ('joins_0', 0)), codes),
        ((('wave_0', 0), ('extra_0', 0)), codes),
        ((('line_0', 0),), (233,) * 2048),
        ((), tuple(range(10))),
    )
    got, _ = verify((tuple(reversed(state.items())), frames))
    assert got[0] == (2, 5, 6, 1, 4, 0, 3, 9, 7, 8)
    assert got[1] == got[4] == got[-2] == tuple(range(10))
    assert got[2] == got[3] == tuple(range(1, 11))


def main():
    title = app.label()
    assert type(title) is str and re.fullmatch('[A-Za-z0-9 -]{1,60}', title)
    assert type(app.k()) is int and app.k() == 10
    edges()
    saved = {}
    print('seed case items distinct-layouts distinct-views distinct-clipped-views')
    for seed in (1, 2):
        streams = app.cases(seed)
        assert type(streams) is dict and tuple(streams) == ('ordinary', 'adverse')
        assert streams == app.cases(seed)
        for name, payload in streams.items():
            got, counts = verify(payload)
            assert 3000 <= counts[0] <= 8000
            initial, frames = payload
            assert app.special((initial, frames[:18])) == got[:18]
            if seed == 1:
                saved[name] = payload, got
            else:
                (old_initial, old_frames), old_answers = saved[name]
                assert initial != old_initial and frames != old_frames
                assert got != old_answers
                assert app.special(saved[name][0]) == old_answers
            assert app.label() == title and app.k() == 10
            print(seed, name, *counts)
        assert streams == app.cases(seed)
    print('All checks passed.')


if __name__ == '__main__':
    main()
