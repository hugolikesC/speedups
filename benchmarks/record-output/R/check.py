"""Validate generated snapshots and reference bytes without a candidate."""
import json
import random

from workload import cases


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def wire(obj):
    return json.dumps(obj, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def own(obj, identities):
    # All checked objects stay alive. Use identity only to detect shared mutable
    # containers. Version stability below uses full serialized bytes.
    require(id(obj) not in identities, "shared mutable container")
    identities.add(id(obj))


def payload(obj, identities, depth=0):
    require(depth <= 32, "JSON depth")
    if type(obj) in (dict, list):
        own(obj, identities)
        if type(obj) is dict:
            require(all(type(k) is str for k in obj), "payload key")
            obj = obj.values()
        for child in obj:
            payload(child, identities, depth + 1)
    elif type(obj) is int:
        require(abs(obj) <= 10**18, "JSON integer")
    else:
        require(obj is None or type(obj) in (str, bool), "JSON scalar")


def status(tick, table, values):
    require(len(table) == 96, "probe count")
    down = 9 <= tick <= 12
    require(list(table.values()).count(0) == (12 if down else 0), "shared outage")
    now = 480 + tick // 2
    for name, version in table.items():
        lost = name.startswith("Café/")
        item = values[version]
        if down and lost:
            require(item == {"link": "down", "since_second": 29070}, "outage payload")
            continue
        sampled, probe = divmod(version - 1, 96)
        due = now - (now - probe) % 15
        if lost and due in (485, 486):
            due -= 15  # No packet was delivered during the restart.
        require(sampled == due == item["sample_minute"] and item["link"] == "up", "packet time")
        require(0 <= item["reading"]["humidity_pct"] <= 100, "humidity")


def vibration(tick, table, values):
    missing = tick in (9, 10)
    require(len(table) == (60 if missing else 64), "probe count")
    for name, version in table.items():
        held = name.startswith("line-2/fan-2/")
        require(not (missing and held), "expired gateway")
        measured = 7 if held and tick in (8, 11) else tick
        item = values[version]
        require(version // 64 == measured and item["end_ms"] == (measured + 1) * 100, "window")
        require(item["samples_per_axis"] == 200, "sample count")
        rms, peak = item["rms_mg"], item["peak_mg"]
        require(len(rms) == len(peak) == 3 and all(0 <= r <= p for r, p in zip(rms, peak)),
                "axis summary")


def inspect(frames, validate, identities):
    require(type(frames) is list and 12 <= len(frames) <= 36, "snapshot list")
    own(frames, identities)
    history, prior = {}, set()
    previous = None
    total = restored = unchanged = 0
    for tick, pair in enumerate(frames):
        require(type(pair) is tuple and len(pair) == 2, "snapshot pair")
        table, values = pair
        require(type(table) is type(values) is dict and 30 <= len(table) <= 300, "tables")
        own(table, identities)
        own(values, identities)
        require(all(type(k) is str and type(v) is int and v >= 0 for k, v in table.items()), "IDs")
        active = set(table.values())
        require(all(type(k) is int for k in values) and set(values) == active, "ID coverage")
        restored += len((active - prior) & history.keys())
        prior = active
        for version, value in values.items():
            payload(value, identities)
            encoded = wire(value)
            require(history.setdefault(version, encoded) == encoded, "changed version")
        validate(tick, table, values)
        result = wire([[k, values[table[k]]] for k in sorted(table)]) + b"\n"
        total += len(result)
        unchanged += previous == result
        previous = result
    require(60 * 1024 <= total and total * 5 <= 7 * 1024**2, "output byte budget")
    return total, restored, unchanged


def main():
    before = random.getstate()
    saved, identities = {}, set()
    for seed in (1, 2):
        streams = cases(seed)
        saved[seed] = streams, wire(streams)
        require(type(streams) is dict and list(streams) == ["r-sensor-status", "r-fan-vibration"],
                "case order")
        for name, validate, expected in (("r-sensor-status", status, (12, 14)),
                                         ("r-fan-vibration", vibration, (4, 0))):
            total, restored, same = inspect(streams[name], validate, identities)
            require((restored, same) == expected, "returning IDs or unchanged frames")
            print(seed, name, total, "bytes,", restored, "returning IDs,", same, "unchanged")
    for seed, (streams, original) in saved.items():
        repeat = cases(seed)
        require(streams == repeat and wire(repeat) == original == wire(streams), "replay or mutation")
    require(saved[1][1] != saved[2][1] and random.getstate() == before, "seed isolation")


if __name__ == "__main__":
    main()
