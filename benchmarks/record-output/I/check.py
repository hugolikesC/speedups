"""Validate both requested draws, the version contract and the scoring rules."""

import json
from workload import cases


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def wire(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def check_payload(value, containers, depth=0):
    require(depth <= 32, "nesting")
    if type(value) in (list, dict):
        # This checks only for shared mutable containers. Compare content as bytes.
        require(id(value) not in containers, "shared list or dictionary")
        containers.add(id(value))
        if type(value) is dict:
            require(all(type(k) is str for k in value), "payload keys")
            value = value.values()
        for item in value:
            check_payload(item, containers, depth + 1)
    elif type(value) is int:
        require(abs(value) <= 10**18, "integer size")
    else:
        require(value is None or type(value) in (bool, str), "payload type")


def validate_stream(frames, replay):
    require(type(frames) is list and 12 <= len(frames) == len(replay) <= 36, "snapshots")
    ledger = {}
    containers = set()
    previous = set()
    last = None
    total = returned = unchanged = 0
    for frame, again in zip(frames, replay):
        require(type(frame) is tuple and len(frame) == 2, "snapshot pair")
        table, values = frame
        require(type(table) is dict and type(values) is dict, "snapshot dictionaries")
        require(30 <= len(table) <= 300, "table size")
        require(all(type(k) is str for k in table), "names")
        require(all(type(v) is int and v >= 0 for v in table.values()), "version ID")
        require(all(type(v) is int for v in values), "payload ID")
        active = set(table.values())
        require(active == set(values), "exact coverage")
        for container in (table, values):
            require(id(container) not in containers, "shared snapshot")
            containers.add(id(container))
        for version, payload in values.items():
            check_payload(payload, containers)
            if version in ledger and version not in previous:
                returned += 1
            data = wire(payload)
            require(ledger.setdefault(version, data) == data, "version changed bytes")
        previous = active
        require(wire(frame) == wire(again), "deterministic IDs, values and order")
        output = wire([[k, values[table[k]]] for k in sorted(table)]) + b"\n"
        total += len(output)
        unchanged += output == last
        last = output
    require(60 * 1024 <= total <= 14 * 1024**2 // 10, "output size")
    require(returned > 0, "missing reintroduction")
    return total, returned, unchanged


def court_rules(frames):
    special = "Hall A · Court 1"
    opening = frames[0][0][special]
    require(len(frames) == 24, "court polls")
    require(frames[3][0][special] != opening and frames[6][0][special] == opening, "undo")
    require(frames[7][1][frames[7][0][special]]["points"] == [20, 21], "corrected score")
    previous = {}
    for second, (table, values) in enumerate(frames):
        require(len(table) == 32 and list(table.values()).count(0) == 8, "waiting courts")
        require(values[0] == {"status": "waiting"}, "waiting text")
        live = {name: values[v] for name, v in table.items() if v}
        require(all(len(row["pairs"]) == 2 for row in live.values()), "two sides")
        require(len({p for row in live.values() for p in row["pairs"]}) == 48, "draw")
        for name, row in live.items():
            left, right = row["points"]
            lo, hi = sorted((left, right))
            require(0 <= lo <= hi <= 30, "score range")
            won = hi == 30 or (hi >= 21 and hi - lo >= 2)
            require(row["status"] == ("final" if won else "live"), "status")
            server = row["server"]
            if won:
                require(server is None, "finished game")
            else:
                require(type(server) is int and server in (0, 1), "server")
            if second == 0 or row == previous[name]:
                continue
            prior = previous[name]
            require(prior["status"] == "live" and prior["pairs"] == row["pairs"], "fixture")
            if name == special and second == 6:
                require(row["points"] == [20, 20] and prior["points"] == [21, 20], "retraction")
                continue
            delta = (left - prior["points"][0], right - prior["points"][1])
            require(delta in ((1, 0), (0, 1)), "one rally per change")
            require(won or server == delta.index(1), "rally winner serves")
        previous = live


def race_rules(frames):
    require(len(frames) == 25 and wire(frames[12]) == wire(frames[10]), "race withdrawal")
    distance = {bib: 0 for bib in range(101, 197)}
    old_order = None
    moved = False
    for tick, (table, values) in enumerate(frames[:12] + frames[13:], 1):
        rows = [values[table[k]] for k in sorted(table)]
        bibs = [row["bib"] for row in rows]
        require(sorted(bibs) == sorted(distance), "field")
        require(rows == sorted(rows, key=lambda r: (-r["distance_cm"], r["bib"])), "standings")
        moved |= old_order is not None and bibs != old_order
        old_order = bibs
        for row in rows:
            bib, cm = row["bib"], row["distance_cm"]
            require(row["elapsed_s"] == 5 * tick, "race clock")
            require(row["gap_cm"] == rows[0]["distance_cm"] - cm, "gap")
            speed, remainder = divmod(cm - distance[bib], 5)
            require(remainder == 0 and 320 <= speed <= 455, "stride")
            seconds, fraction = divmod(100000, speed)
            require(row["pace_s_per_km"] == seconds + (2 * fraction >= speed), "pace")
            distance[bib] = cm
    require(moved, "no rank changes")


def main():
    rules = {"badminton-courts": court_rules, "race-standings": race_rules}
    print("seed case bytes returned_ids unchanged_outputs")
    for seed in (1, 2):
        streams, replay = cases(seed), cases(seed)
        require(type(streams) is dict and streams.keys() == replay.keys() == rules.keys(), "cases")
        for name, check in rules.items():
            total, returned, unchanged = validate_stream(streams[name], replay[name])
            require(returned == (1 if name == "badminton-courts" else 96), "restored IDs")
            check(streams[name])
            print(seed, name, total, returned, unchanged)


if __name__ == "__main__":
    main()
