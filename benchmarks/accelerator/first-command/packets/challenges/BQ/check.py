"""Validate the request streams and independently reconstruct stdout."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


class Violation(Exception):
    pass


def unique_fields(items):
    obj = dict(items)
    assert len(obj) == len(items)
    return obj


def signed(values):
    assert type(values) is list
    assert all(type(x) is int and abs(x) <= 1000000 for x in values)


def answer(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is type(source) is str
    if kind == "sum":
        assert source == "sum(row[0]*row[1] + row[2] - row[3] for row in parts)"
        assert type(data) is dict and data.keys() == {"parts"}
        rows = data["parts"]
        assert type(rows) is list and 1 <= len(rows) <= 16384
        for row in rows:
            signed(row)
            assert len(row) == 4
        return sum(a * b + c - d for a, b, c, d in rows)

    if kind == "ranges":
        assert type(data) is dict and data.keys() == {"n"}
        n = data["n"]
        assert type(n) is int and 0 <= n <= 10**15
        if source == "sum(j + 1 for i in range(n) for j in range(i + 1))":
            assert n <= 31
            return sum(j + 1 for i in range(n) for j in range(i + 1))
        assert source == "sum(2*i + 1 for i in range(n))"
        if n <= 128:
            return sum(2 * i + 1 for i in range(n))
        # Pair the first and last terms, then take any middle term.
        pairs, odd = divmod(n, 2)
        return pairs * (1 + (2 * n - 1)) + (2 * pairs + 1) * odd

    assert source == "" and type(data) is list and len(data) == 3
    if kind == "step":
        state, schedule, ticks = data
        signed(state)
        d = len(state)
        assert 1 <= d <= 16 and type(schedule) is list and 1 <= len(schedule) <= 16
        assert type(ticks) is int and ticks <= 10**15
        for matrix in schedule:
            assert type(matrix) is list and len(matrix) == d
            for row in matrix:
                signed(row)
                if len(row) != d + 1:
                    raise Violation("width")
        if ticks < 0:
            raise Violation("ticks")
        assert ticks <= 6
        for i in range(ticks):
            previous = state + [1]
            state = [sum(a * b for a, b in zip(row, previous))
                     for row in schedule[i % len(schedule)]]
            assert all(v.bit_length() <= 300 for v in state)
        return state

    assert kind == "walk"
    nxt, costs, queries = data
    signed(costs)
    n = len(costs)
    assert type(nxt) is list and 1 <= n == len(nxt) <= 200000
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert type(queries) is list and len(queries) <= 200000
    replies = []
    for query in queries:
        assert type(query) is list and len(query) == 2
        node, steps = query
        assert type(node) is type(steps) is int
        assert 0 <= node < n and 0 <= steps <= 10**15
        if nxt[node] == node:
            total = steps * costs[node]
        else:
            assert steps <= 9
            total = 0
            for _ in range(steps):
                total += costs[node]
                node = nxt[node]
        replies.append([node, total])
    return replies


def check():
    fixtures = cases()
    assert type(fixtures) is tuple and len(fixtures) == 8 and fixtures == cases()
    invalid = {"extraline": (129, "limit"), "overrepeat": (129, "limit"),
               "negativeend": (128, "ticks"), "raggedend": (128, "width")}
    lengths = {"limitlf": 128, "reversecrlf": 128, "belowlimit": 127, "emptywalks": 128}
    seen, mixed, endings = set(), 0, set()
    for case in fixtures:
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and label.isascii() and label.islower() and label.isalpha()
        assert label not in seen
        seen.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40 * 1024
        normalized = raw.replace(b"\r\n", b"\n")
        assert b"\r" not in normalized
        lines = normalized.removesuffix(b"\n").split(b"\n")
        assert all(line.strip() for line in lines)
        issues, responses, kinds = [], [], set()
        for position, line in enumerate(lines, 1):
            request = json.loads(line, object_pairs_hook=unique_fields)
            if position > 128:
                issues.append((position, "limit"))
            try:
                result = answer(request)
            except Violation as exc:
                issues.append((position, str(exc)))
            else:
                responses.append(json.dumps(result, separators=(",", ":")).encode("ascii"))
                kinds.add(request[0])
        if expected is None:
            assert issues == [invalid[label]] and issues[0][0] == len(lines)
        else:
            assert not issues and len(lines) == lengths[label]
            assert type(expected) is bytes and expected == b"\n".join(responses) + b"\n"
            mixed += len(kinds) == 4
            endings.add((b"\r\n" in raw, raw.endswith(b"\n")))
    assert seen == set(invalid) | set(lengths)
    assert mixed == 2 and len(endings) == 4

    # Verify the paired streams independently of their individual answers.
    streams = {name: raw.splitlines() for name, raw, _ in fixtures}
    assert streams["reversecrlf"] == streams["limitlf"][::-1]
    assert streams["extraline"][:-1] == streams["limitlf"]
    assert streams["negativeend"][:-1] == streams["limitlf"][:-1]
    assert streams["raggedend"][:-1] == streams["belowlimit"]
    assert streams["overrepeat"] == [streams["emptywalks"][0]] * 129


if __name__ == "__main__":
    check()
