"""Check snapshot types, version history, isolation and transit semantics."""

import json

from workload import cases


def _json(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def _claim(container, owner, owners):
    # All frames stay alive. Identity here detects shared mutable storage.
    # Version equality is checked separately using the actual serialized text.
    assert owners.setdefault(id(container), owner) == owner


def _payload(value, owner, owners, depth=0):
    kind = type(value)
    if kind is int:
        assert abs(value) <= 10**18
    elif kind is list or kind is dict:
        assert depth < 32
        _claim(value, owner, owners)
        if kind is dict:
            assert all(type(k) is str for k in value)
        for part in value.values() if kind is dict else value:
            _payload(part, owner, owners, depth + 1)
    else:
        assert value is None or kind is bool or kind is str


def _stream(name, frames, owners):
    assert type(frames) is list and 12 <= len(frames) <= 36
    history, previous = {}, {}
    returns = aliases = same = size = 0
    for index, frame in enumerate(frames):
        assert type(frame) is tuple and len(frame) == 2
        table, values = frame
        assert type(table) is type(values) is dict
        owner = name, index
        _claim(table, owner, owners)
        _claim(values, owner, owners)
        assert 30 <= len(table) <= 300 and all(type(k) is str for k in table)
        assert all(type(v) is int and v >= 0 for v in table.values())
        assert all(type(v) is int and v >= 0 for v in values)
        assert set(table.values()) == set(values)
        aliases += len(table) - len(values)
        returns += len((set(values) - set(previous.values())) & history.keys())
        same += table == previous
        for version, row in values.items():
            _payload(row, owner, owners)
            text = _json(row)
            assert history.setdefault(version, text) == text, (name, index, version)
        previous = table
        rows = [[k, values[table[k]]] for k in sorted(table)]
        wire = (_json(rows) + "\n").encode("ascii")
        assert wire.count(b"\n") == 1 and wire.endswith(b"]\n")
        size += len(wire)
    assert 60 * 1024 <= size and 5 * size <= 7 * 1024**2
    print(name, len(frames), "frames,", size, "bytes,", returns, "version returns,",
          aliases, "extra names sharing versions,", same, "unchanged refreshes")
    return len(history), returns, aliases, same


def _check_displays(frames):
    assert len(frames) == 24
    prior = {}
    for minute, (table, rows) in zip(sorted([*range(22), 4, 14]), frames):
        offline = 9 <= minute <= 11
        assert len(table) == (60 if offline else 64)
        assert len(rows) == 32
        for p in range(1, 9):
            trips = []
            for pos in range(1, 5):
                first = table[f"Platform {p} · north / row {pos}"]
                second = f"Platform {p} · south / row {pos}"
                if offline and p == 6:
                    assert second not in table
                else:
                    assert table[second] == first
                item = rows[first]
                if p == 3 and pos == 4 and minute in (5, 8, 11, 14):
                    assert first == 0 and item["notice"] and item["minutes"] is None
                else:
                    assert first > 0 and item["minutes"] >= 0
                    arrival = minute + item["minutes"]
                    assert not trips or trips[-1][0] < arrival
                    trips.append((arrival, item["line"], item["to"], item["lowFloor"]))
            # An arrival still on the horizon moves up as earlier rows expire.
            retained = [t for t in prior.get(p, ()) if t[0] >= minute]
            overlap = min(len(retained), len(trips))
            assert trips[:overlap] == retained[:overlap]
            prior[p] = trips


def _check_timetable(frames):
    assert len(frames) == 21
    tables = [t for t, _ in frames]
    assert [len(t) for t in tables] == [48] * 13 + [64] * 7 + [48]
    for _, values in frames:
        for row in values.values():
            offsets = [c["offset"] for c in row["calls"]]
            starts = row["starts"]
            assert len(offsets) == 7 and offsets[0] == 0 and min(starts) >= 0
            assert all(x < y for x, y in zip(offsets, offsets[1:]))
            assert all(x < y for x, y in zip(starts, starts[1:]))
            assert starts[-1] + offsets[-1] < 24 * 60

    # Each trial shifts one entire direction at a time. A review either
    # retains both shifts or restores the original outbound version.
    for i in range(0, 12, 3):
        keys = []
        for j in (i, i + 1):
            old, new = tables[j:j + 2]
            key, = [k for k in old if old[k] != new[k]]
            keys.append(key)
            before = frames[j][1][old[key]]["starts"]
            after = frames[j + 1][1][new[key]]["starts"]
            shifts = {b - a for a, b in zip(before, after)}
            assert len(before) == len(after) and len(shifts) == 1 and shifts <= set(range(2, 7))
        a, b = keys
        assert a.endswith("→ / weekday") and b == a.replace("→", "←")
        reverted = dict(tables[i + 2])
        reverted[a] = tables[i][a]
        assert tables[i + 3] in (reverted, tables[i + 2])

    for key, version in tables[13].items():
        if key.endswith("holiday"):
            assert version == tables[13][key.replace("holiday", "sunday")]
    notes = [sum(row["note"] is not None for row in values.values()) for _, values in frames]
    assert notes == [0] * 16 + [1, 2, 1, 1, 0]
    assert tables[19] == {k.replace("holiday", "festival"): v for k, v in tables[18].items()}
    assert tables[-1] == tables[12]


def main():
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    for seed in (1, 2):
        streams = cases(seed)
        assert type(streams) is dict and list(streams) == ["m-station-displays", "m-timetable-edits"]
        owners = {}
        print("Seed", seed)
        for name, frames in streams.items():
            stats = _stream(name, frames, owners)
            if name == "m-station-displays":
                assert stats == (701, 3, 756, 2)
                _check_displays(frames)
            else:
                assert stats == (58, 2, 107, 2)
                _check_timetable(frames)
        # A second build must preserve history, including nested key order.
        saved = _json(streams)
        replay = cases(seed)
        assert saved == _json(replay) == _json(streams)
    print("All checks passed.")


if __name__ == "__main__":
    main()
