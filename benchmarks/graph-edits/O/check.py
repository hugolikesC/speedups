"""Validate both graphs and compare every target with a direct domain model."""

if __package__:
    from .workload import cases
else:
    from workload import cases


def _same(x, y):
    return type(x) is type(y) and x == y


def _legal(value):
    if type(value) is int:
        return -(2**63) <= value < 2**63
    if type(value) is str:
        return len(value.encode("utf-8")) < 4096
    return value is None or (type(value) is bytes and len(value) < 4096)


def _structure(case):
    assert type(case) is tuple and len(case) == 4
    initial, nodes, targets, frames = case
    assert type(initial) is type(nodes) is type(targets) is tuple
    m, n = len(initial), len(nodes)
    assert 10 <= m <= 600 and 200 <= n <= 3000 and 1 <= len(targets) <= 160
    assert type(frames) is list and 36 <= len(frames) <= 160 and frames[0] == {}
    assert 20000 <= n * len(frames) <= 120000
    assert all(_legal(x) for x in initial)
    assert all(type(i) is int and 0 <= i < m + n for i in targets)
    for edits in frames:
        assert type(edits) is dict
        assert all(type(i) is int and 0 <= i < m and _legal(x) for i, x in edits.items())
    reachable = set(targets)
    for j in reversed(range(n)):
        assert type(nodes[j]) is tuple and len(nodes[j]) == 2
        fn, parents = nodes[j]
        assert callable(fn) and type(parents) is tuple
        assert all(type(p) is int and 0 <= p < m + j for p in parents)
        if m + j in reachable:
            reachable.update(parents)
    assert len(reachable) == m + n


def _compute(case, state):
    _, nodes, targets, _ = case
    values = list(state)
    for fn, parents in nodes:
        args = tuple(values[i] for i in parents)
        value = fn(*args)
        assert _legal(value)
        values.append(value)
    return tuple(values[i] for i in targets)


def _rooms(state):
    def summary(used, flagged, lost):
        review = flagged >= max(2, (used + 2) // 3)
        label = (None, "comfort", "sensors", "both")[int(review) + 2 * int(lost > 0)]
        return used, flagged, lost, label

    floors, rooms = [], []
    for floor in range(8):
        goal = state[floor]
        used = flagged = lost = 0
        for room in range(8):
            pos = 8 + 24 * floor + 3 * room
            temp, humid, active = state[pos:pos + 3]
            assert active in (0, 1)
            assert humid is None or 0 <= humid <= 100
            used += active
            if temp is None or humid is None:
                label = "offline"
                lost += 1
            elif active == 0:
                label = "idle"
            elif abs(temp - goal) > 15:
                label = "warm" if temp > goal else "cool"
                flagged += 1
            elif not 35 <= humid <= 60:
                label = "dry" if humid < 35 else "humid"
                flagged += 1
            else:
                label = "ok"
            rooms.append(label)
        floors.append(summary(used, flagged, lost))
    building = summary(*(sum(row[i] for row in floors) for i in range(3)))
    return building + tuple(x for row in floors for x in row) + tuple(rooms)


def _solar(state):
    def summary(pairs):
        count = len(pairs)
        watts = sum(x for x, _ in pairs)
        expected = sum(y for _, y in pairs)
        low = sum(1 for x, y in pairs if y >= 1000 and 100 * x < 80 * y)
        deficit = sum(y - x for x, y in pairs if x < y)
        ratio = None if not count or expected // count < 1000 else watts * 1000 // expected
        return count, watts, expected, low, deficit, ratio

    fleet, zones = [], []
    for pos in range(0, 120, 10):
        sun, temp = state[pos:pos + 2]
        per_meter = (sun * (1_087_500 - 350 * temp) + 100_000) // 200_000
        pairs = [(p, per_meter) for p in state[pos + 2:pos + 10] if p is not None]
        assert sun >= 0 and all(power >= 0 for power, _ in pairs)
        zones.extend(summary(pairs))
        fleet.extend(pairs)
    return summary(fleet) + tuple(zones)


def _check(case, state, reference):
    actual = _compute(case, state)
    expected = reference(state)
    assert len(actual) == len(expected) and all(_same(x, y) for x, y in zip(actual, expected))
    return actual


def _edges(office, solar):
    state = [220] * 8 + [220, 45, 0] * 64
    state[8:32] = [204, 32, 1, 236, 70, 1, 205, 35, 1, 235, 60, 1,
                   220, 60, 1, 220, 35, 1, 220, 45, 0, None, 45, 0]
    result = _check(office, state, _rooms)
    assert result[:4] == (6, 2, 1, "both")
    assert result[36:44] == ("cool", "warm", "ok", "ok", "ok", "ok", "idle", "offline")
    state[28] = 1
    assert _check(office, state, _rooms)[:4] == (7, 2, 1, "sensors")

    state = ([200, 250] + [None] * 8) * 12
    state[2:6] = [799, 800, 0, 2000]
    state[10], state[12] = 199, 0
    result = _check(solar, state, _solar)
    assert result[:6] == (5, 3599, 4995, 2, 2396, None)
    assert result[6:12] == (4, 3599, 4000, 2, 1401, 899)
    assert result[12:18] == (1, 0, 995, 0, 995, None)
    assert result[18:24] == (0, 0, 0, 0, 0, None)


def check(seed):
    data, again = cases(seed), cases(seed)
    assert type(data) is type(again) is dict
    assert list(data) == list(again) == ["o-room-comfort", "o-solar-output"]
    for (name, case), reference in zip(data.items(), (_rooms, _solar)):
        _structure(case)
        initial, nodes, targets, frames = case
        init2, nodes2, targets2, frames2 = again[name]
        assert initial == init2 and targets == targets2 and frames == frames2
        assert [p for _, p in nodes] == [p for _, p in nodes2]
        state = list(initial)
        previous = None
        effective = changed = stable = 0
        for edits in frames:
            if reference is _rooms:
                assert len(edits) <= 2
            else:
                assert len(edits) in (0, 120)
            for i, value in edits.items():
                effective += int(not _same(state[i], value))
                state[i] = value
            out = _check(case, state, reference)
            replay = _compute(again[name], state)
            assert all(_same(x, y) for x, y in zip(out, replay))
            if previous is not None:
                differences = sum(not _same(a, b) for a, b in zip(previous, out))
                changed += differences
                stable += int(differences == 0)
            previous = out
        print(seed, name, len(nodes) * len(frames), "nodes per full replay,", effective,
              "effective edits,", changed, "changed targets,", stable, "stable transitions")
    _edges(*data.values())


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for seed in (1, 2):
        check(seed)
