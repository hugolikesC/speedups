"""Untimed contract and scenario checks for the two generated streams."""
import json
import re
from collections import Counter

from workload import _FIELDS, _report, _summary, cases


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def compact(obj):
    text = json.dumps(obj, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return text.encode("ascii")


def payload(obj, depth=0):
    kind = type(obj)
    if obj is None or kind in (str, bool):
        return
    if kind is int:
        require(abs(obj) <= 10**18, "oversize integer")
        return
    require(kind in (dict, list) and depth < 32, "bad type or depth")
    if kind is dict:
        require(all(type(k) is str for k in obj), "non-string payload key")
        obj = obj.values()
    for item in obj:
        payload(item, depth + 1)


def inspect(frames):
    require(type(frames) is list and 12 <= len(frames) <= 36, "frame count")
    history, previous, returned = {}, {}, set()
    changes = []
    size = bindings = 0
    for frame in frames:
        require(type(frame) is tuple and len(frame) == 2, "bad snapshot")
        table, values = frame
        require(type(table) is dict and type(values) is dict, "snapshot maps")
        require(30 <= len(table) <= 300, "table size")
        require(all(type(k) is str and re.fullmatch("[a-z]+(-[a-z]+)+", k)
                    for k in table), "entity name")
        for ids in (table.values(), values):
            require(all(type(i) is int and i >= 0 for i in ids), "version type")
        require(values.keys() == set(table.values()), "expected exactly the live IDs")
        returned.update((values.keys() - set(previous.values())) & history.keys())
        for i, obj in values.items():
            payload(obj)
            blob = compact(obj)
            require(history.setdefault(i, blob) == blob, "version changed bytes")
        if previous:
            keys = table.keys() | previous.keys()
            changes.append(sum(table.get(k) != previous.get(k) for k in keys))
        previous = table
        bindings += len(table)
        size += len(compact([[k, values[table[k]]] for k in sorted(table)]) + b"\n")

    require(60 * 1024 <= size and size * 10 <= 14 * 1024**2, "wire size")
    require(returned, "no ID absent and later reintroduced")
    require(len(set(history.values())) == len(history), "duplicate versions of the same report")
    return changes, (len(frames), bindings, sum(changes), changes.count(0),
                     len(history), len(returned), size)


def check_pickup(frames, changes):
    require(changes == [0, 1, 0, 1, 14, 0, 30, 0, 16, 112, 0, 14,
                        0, 14, 0, 112, 1, 0, 15, 0, 14, 0, 0], "daily changes")
    for day, (table, values) in enumerate(frames):
        require(table.keys() == frames[0][0].keys(), "store roster changed")
        policies = [values[i] for i in table.values()]
        require(Counter(p["handoff"] for p in policies) == {"counter": 112, "locker": 16},
                "pickup mix")
        require(all(p["slots"]["last"] == "22:00" for p in policies if p["handoff"] == "locker"),
                "locker override lost")
        if day in (1, 4, 9, 16, 23):
            require(compact(frames[day]) == compact(frames[0]), "default policy restoration")


def check_catalog(frames, changes):
    require(changes == [64] * 5 + [90, 90] + [64] * 6 + [90] + [72] * 6, "feed changes")
    require(compact(frames[5]) == compact(frames[7]), "preview rollback")
    require(frames[5][1].keys().isdisjoint(frames[6][1]), "preview kept old IDs")
    for index in (6, 14):
        old, before = frames[index - 1]
        new, after = frames[index]
        added = {key.split("-", 1)[0] + "-minimum-order" for key in old}
        require(new.keys() == old.keys() | added, "wrong columns in new profile")
        for name in old:
            prior, current = before[old[name]], after[new[name]]
            a, b = prior["counts"], current["counts"]
            require(a["blank"] == b["blank"] and a["outOfRange"] <= b["outOfRange"],
                    "inconsistent counts after tightening")
            require(current["integer"]["maximum"] < prior["integer"]["maximum"],
                    "upper limit did not decrease")
    previous = {}
    for index, (table, values) in enumerate(frames):
        revised = index == 6 or index >= 14
        require(len(table) == (90 if revised else 80), "profile size")
        rows = {}
        for name, version in table.items():
            feed, field = name.split("-", 1)
            obj = values[version]
            rule, counts, first = obj["integer"], obj["counts"], obj["firstRejection"]
            n, blank, outside = counts["rows"], counts["blank"], counts["outOfRange"]
            require(obj["column"] == field and rows.setdefault(feed, n) == n, "column mismatch")
            require(0 <= blank <= blank + outside <= n, "invalid counts")
            rejected = outside + (blank if rule["required"] else 0)
            require((first is None) == (rejected == 0), "first rejection missing or spurious")
            if first is not None:
                x = first["value"]
                require(2 <= first["line"] <= n - rejected + 2, "invalid line")
                if x is None:
                    require(blank and rule["required"], "optional blank rejected")
                else:
                    require(outside and not rule["minimum"] <= x <= rule["maximum"],
                            "valid row rejected")
        require(len(rows) == 10, "feed count")
        require(not previous or rows.keys() == previous.keys(), "feed roster changed")
        if index in (6, 7, 14):
            require(rows == previous, "input changed during profile switch")
        else:
            increments = [n - previous.get(feed, 0) for feed, n in rows.items()]
            require(increments.count(0) == (2 if index else 0) and
                    all(12 <= n <= 32 for n in increments if n), "append wave")
        previous = rows


def check_limits():
    # Header in row 1. Include optional blanks and values on both inclusive limits.
    columns = {("demo", field): [low] * 5 for field, unit, low, *limits in _FIELDS}
    columns["demo", "dispatch"] = [None, 45, 46, 120, 121]
    columns["demo", "minimum-order"] = [None, 1, 100, 101, 0]
    old, new = [{k: _report(*spec) for k, spec in _summary("demo", columns, revised)}
                for revised in (False, True)]
    require("demo-minimum-order" not in old, "premature field")
    for obj, required, outside, line, value in (
        (old["demo-dispatch"], False, 1, 6, 121),
        (new["demo-dispatch"], True, 3, 2, None),
        (new["demo-minimum-order"], False, 2, 5, 101),
    ):
        require(obj["integer"]["required"] is required, "blank policy")
        require(obj["counts"] == {"rows": 5, "blank": 1, "outOfRange": outside}, "limits")
        require(obj["firstRejection"] == {"line": line, "value": value}, "line or value")


def main():
    check_limits()
    checks = {"pickup-policy-defaults": check_pickup, "catalog-validation-upgrade": check_catalog}
    print("seed case frames bindings changes unchanged versions returning bytes")
    saved = {}
    for seed in (1, 2):
        streams = cases(seed)
        require(type(streams) is dict and streams.keys() == checks.keys(), "case names")
        saved[seed] = streams, compact(streams)
        for name, frames in streams.items():
            changes, totals = inspect(frames)
            checks[name](frames, changes)
            print(seed, name, *totals)
    for seed, (streams, encoded) in saved.items():
        require(compact(cases(seed)) == encoded == compact(streams), "nondeterminism or mutation")
    require(saved[1][1] != saved[2][1], "seed ignored")


if __name__ == "__main__":
    main()
