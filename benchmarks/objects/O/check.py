"""Check the walking route, device readings and ordered compact UTF-8 objects."""

import json

if __package__:
    from .records import cases
else:
    from records import cases


def _items(record):
    return tuple((key, type(value), value) for key, value in record.items())


def _wire(record):
    return json.dumps(record, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def _panel(record, route, step):
    # Recover the nine nearest stations without using a distance sort.
    offsets = ((1, 0, 2, -1, 3, -2, 4, -3, 5) if step % 2
               else (0, 1, -1, 2, -2, 3, -3, 4, -4))
    expected = {}
    for offset in offsets:
        station = route[(step // 2 + offset) % 36]
        for kind in ("beacon", "button", "speaker"):
            prefix = f"{station} / {kind} / "
            connected = record[prefix + "online"]
            charge = record[prefix + "battery_pct"]
            assert type(connected) is bool
            expected[prefix + "online"] = connected
            expected[prefix + "battery_pct"] = charge
            if connected:
                assert type(charge) is int and 1 <= charge <= 100
                if charge <= 15:
                    expected[prefix + "task"] = "Replace battery"
            else:
                assert charge is None
                expected[prefix + "task"] = "Check radio link"
    assert _items(record) == _items(expected)


def _service(before, after, station):
    # With no intervening radio failure, the first open task must clear.
    serviced = False
    for kind in ("beacon", "button", "speaker"):
        prefix = f"{station} / {kind} / "
        task = prefix + "task"
        if task in before and not serviced:
            assert task not in after and after[prefix + "online"] is True
            if before[task] == "Replace battery":
                assert after[prefix + "battery_pct"] == 100
            serviced = True
        else:
            for field in ("online", "battery_pct"):
                assert before[prefix + field] == after[prefix + field]


def _check(seed):
    data = cases(seed)
    assert type(data) is dict and tuple(data) == ("equipment-rounds",)
    frames = data["equipment-rounds"]
    repeat = cases(seed)["equipment-rounds"]
    assert type(frames) is list and len(frames) == len(repeat) == 144
    assert len({id(r) for r in frames + repeat}) == 288
    route = [next(iter(frames[2 * i])).rsplit(" / ", 2)[0] for i in range(36)]
    assert len(set(route)) == 36

    fields = size = common = stable = changed_keys = pure = 0
    for step, record in enumerate(frames):
        assert type(record) is dict and 54 <= len(record) <= 81
        assert all(type(k) is str and len(k) <= 4096 for k in record)
        _panel(record, route, step)
        wire = _wire(record)
        assert _items(json.loads(wire)) == _items(record) == _items(repeat[step])
        assert _wire(repeat[step]) == wire and not wire.endswith(b"\n")
        assert "潮".encode("utf-8") in wire and b'\\"B\\"' in wire
        fields += len(record)
        size += len(wire)
        if not step:
            continue
        prev = frames[step - 1]
        if step % 2 and step % 11:
            _service(prev, record, route[step // 2 % 36])
        old = [k for k in prev if k in record]
        new = [k for k in record if k in prev]
        assert old != new  # relative order changed even ignoring arrivals and departures
        same = sum(type(prev[k]) is type(record[k]) and prev[k] == record[k] for k in old)
        common += len(old)
        stable += same
        changed_keys += prev.keys() != record.keys()
        pure += prev.keys() == record.keys() and same == len(old)
    assert 1500 <= fields <= 40000 and size < 4 * 1024**2
    assert 0 < stable < common and changed_keys and pure
    print(f"seed {seed} passed {len(frames)} records, {fields} fields, {size} bytes, "
          f"{stable}/{common} stable shared keys, {changed_keys} key set changes, "
          f"{pure} pure reorders")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    for seed in (1, 2):
        _check(seed)
