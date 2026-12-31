"""Check the wire format, independently evaluate controls and isolate each fault."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def unique_object(pairs):
    result = {}
    for name, value in pairs:
        assert name.isascii() and name not in result
        result[name] = value
    return result


def unpack(raw):
    assert type(raw) is bytes and 0 < len(raw) < 40 * 1024 and raw.isascii()
    normalized = raw.replace(b"\r\n", b"\n")
    assert b"\r" not in normalized
    lines = normalized.removesuffix(b"\n").split(b"\n")
    assert 1 <= len(lines) <= 128 and all(lines)
    jobs = [json.loads(line, object_pairs_hook=unique_object) for line in lines]
    for job in jobs:
        assert type(job) is list and len(job) == 3
        kind, source, _ = job
        assert kind in ("sum", "ranges", "step", "walk")
        assert type(source) is str and source.isascii()
        assert bool(source) == (kind in ("sum", "ranges"))
    return jobs


def numeric(value):
    if type(value) is list:
        return all(numeric(item) for item in value)
    if type(value) is dict:
        return all(numeric(item) for item in value.values())
    return type(value) is int


def reference(job):
    kind, source, data = job
    assert numeric(data)
    if kind == "sum":
        assert source == "sum((lot[1] - lot[2]) * fee[3] for lot in lots for fee in fees if fee[0] == lot[0])"
        assert type(data) is dict and data.keys() == {"lots", "fees"}
        for rows in data.values():
            assert type(rows) is list and len(rows) <= 16384
            for row in rows:
                assert type(row) is list and len(row) == 4
                assert all(abs(x) <= 1_000_000 for x in row)
        total = 0
        for code, received, returned, _ in data["lots"]:
            for match, _, _, price in data["fees"]:
                if code == match:
                    total += (received - returned) * price
        return total
    if kind == "ranges":
        assert source == "sum(i - j + 1 for i in range(n) for j in range(i + 1))"
        assert type(data) is dict and data.keys() == {"n"}
        assert 0 <= data["n"] <= 64
        return sum(i - j + 1 for i in range(data["n"]) for j in range(i + 1))

    assert type(data) is list and len(data) == 3
    if kind == "step":
        state, schedule, ticks = data
        assert type(state) is list and 1 <= len(state) <= 16
        assert all(abs(x) <= 1_000_000 for x in state)
        assert type(schedule) is list and 1 <= len(schedule) <= 16
        assert 0 <= ticks <= 64
        for matrix in schedule:
            assert type(matrix) is list and len(matrix) == len(state)
            for row in matrix:
                assert type(row) is list and len(row) == 1 + len(state)
                assert all(abs(x) <= 1_000_000 for x in row)
        for tick in range(ticks):
            matrix = schedule[tick % len(schedule)]
            state = [row[-1] + sum(x * w for x, w in zip(state, row)) for row in matrix]
            assert all(abs(x).bit_length() <= 300 for x in state)
        return state

    nxt, cost, queries = data
    assert type(nxt) is type(cost) is type(queries) is list
    assert 1 <= len(nxt) == len(cost) <= 200_000
    assert all(0 <= v < len(nxt) for v in nxt)
    assert all(abs(w) <= 1_000_000 for w in cost)
    assert len(queries) <= 200_000
    answers = []
    for query in queries:
        assert type(query) is list and len(query) == 2
        state, ticks = query
        assert 0 <= state < len(nxt) and 0 <= ticks <= 200
        total = 0
        for _ in range(ticks):
            total += cost[state]
            state = nxt[state]
        answers.append([state, total])
    return answers


def compact(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def main():
    tests = cases()
    assert type(tests) is tuple and len(tests) == 8 and tests == cases()
    index = {}
    for entry in tests:
        assert type(entry) is tuple and len(entry) == 3
        label, raw, expected = entry
        assert type(label) is str and label.isascii() and label.isidentifier()
        assert label.islower() and len(label) <= 12 and label not in index
        jobs = unpack(raw)
        index[label] = (raw, jobs, expected)
        assert {j[0] for j in jobs} == {"sum", "ranges", "step", "walk"}
        if expected is not None:
            assert type(expected) is bytes
            assert expected == b"".join(compact(reference(job)) + b"\n" for job in jobs)
        else:
            assert len(jobs) >= 3 and not numeric(jobs[-1][2])
            for job in jobs[:-1]:
                reference(job)

    pairs = (
        ("fees", "fraction", ("fees", 3, 3), float, 258),
        ("slots", "quoted", ("n",), str, 35),
        ("passes", "boolean", (1, 0, 1, 2), bool, [5, 11]),
        ("routes", "nulltick", (2, 4, 1), type(None), [[0, 7], [1, 15], [1, 0], [0, 7], [2, 0]]),
    )
    for valid, invalid, path, wrong_type, final_answer in pairs:
        good_raw, good, stdout = index[valid]
        bad_raw, bad, failure = index[invalid]
        assert failure is None and stdout.splitlines()[-1] == compact(final_answer)
        assert good_raw.splitlines(True)[:-1] == bad_raw.splitlines(True)[:-1]
        assert good_raw.endswith(b"\n") == bad_raw.endswith(b"\n")
        assert len(good) == len(bad) and good[:-1] == bad[:-1]
        before, after = good[-1][2], bad[-1][2]
        for key in path[:-1]:
            before, after = before[key], after[key]
        leaf = path[-1]
        assert type(before[leaf]) is int and type(after[leaf]) is wrong_type
        # Repair exactly one leaf, then compare encoded bytes. Plain
        # equality in Python could otherwise equate a boolean to an integer.
        after[leaf] = before[leaf]
        assert compact(bad[-1]) == compact(good[-1])
    print("Verified four complete outputs and four single-field failures")


if __name__ == "__main__":
    main()
