"""Untimed graph audits and independent route calculations for both seeds."""

from heapq import heappop, heappush

import workload


def _value(x):
    # Both applications have integer quantities and an absent-route marker.
    return x is None or (type(x) is int and 0 <= x < 2**63)


def _validate(case):
    assert type(case) is tuple and len(case) == 4
    initial, nodes, targets, frames = case
    m, n = len(initial), len(nodes)
    assert type(initial) is type(nodes) is type(targets) is tuple
    assert type(frames) is list and 36 <= len(frames) <= 160
    assert 10 <= m <= 600 and 200 <= n <= 3000 and 1 <= len(targets) <= 160
    assert 20000 <= n * len(frames) <= 120000 and frames[0] == {}
    assert all(_value(v) for v in initial)
    for edits in frames:
        assert type(edits) is dict
        assert all(type(i) is int and 0 <= i < m and _value(v) for i, v in edits.items())
    assert all(type(i) is int and 0 <= i < m + n for i in targets)
    used = set(targets)
    for j in reversed(range(n)):
        assert type(nodes[j]) is tuple and len(nodes[j]) == 2
        fn, parents = nodes[j]
        assert callable(fn) and type(parents) is tuple
        assert all(type(p) is int and 0 <= p < m + j for p in parents)
        if m + j in used:
            used.update(parents)
    assert used == set(range(m + n))


def _transit_oracle(seed):
    # Enumerate departures. Even six legs of 30 minutes plus 14 minutes
    # waiting and 3 minutes transferring per leg finish before 13:00.
    links = workload.services(seed)
    assert len(links) == 108
    assert all(0 <= s.source < s.stop <= 42 and 0 <= s.transfer <= 3
               and 0 <= s.phase < s.headway <= 15 for s in links)
    events = sorted((t, s.source, s.stop, s.transfer, i)
                    for i, s in enumerate(links, 3)
                    for t in range(s.phase, 780, s.headway) if t >= 420)

    def expected(state):
        assert state[:3] == [420, 450, 480] and len(state) == 111
        assert all(v is None or 1 <= v <= 30 for v in state[3:])
        results = []
        for start in state[:3]:
            best = [start] + [None] * 42
            for departure, u, v, change, i in events:
                ride = state[i]
                if ride is None or best[u] is None or departure - best[u] < change:
                    continue
                at = departure + ride
                if best[v] is None or at < best[v]:
                    best[v] = at
            results.extend(best[36:])
        return tuple(results)

    return expected


def _search(graph, origin):
    # Forward Dijkstra, tracking whether a paid road has already been used.
    queue = [(0, origin, False)]
    settled = {}
    while queue:
        distance, u, paid = heappop(queue)
        if (u, paid) in settled:
            continue
        settled[u, paid] = distance
        for v, cost, toll in graph[u]:
            heappush(queue, (distance + cost, v, paid or toll))
    possible = [settled[72, flag] for flag in (False, True) if (72, flag) in settled]
    return min(possible, default=None), settled.get((72, False))


def _road_oracle(seed):
    roads = workload.roads(seed)
    assert len(roads) == 202 and all(0 <= r.source < r.end <= 72 for r in roads)

    def expected(state):
        graph = [[] for _ in range(73)]
        assert len(state) == len(roads)
        for r, speed in zip(roads, state):
            if speed is None:
                continue
            assert 8 <= speed <= r.limit
            seconds, remainder = divmod(3600 * r.metres, 1000 * speed)
            cost = seconds + int(remainder != 0) + r.signal
            graph[r.source].append((r.end, cost, r.tolled))
        free_choice, no_toll = zip(*(_search(graph, j) for j in range(9)))
        return free_choice + no_toll

    return expected


def _replay(case, oracle):
    initial, nodes, targets, frames = case
    state = list(initial)
    outputs, changes = [], []
    for index, edits in enumerate(frames):
        if index:
            changes.append(sum(state[i] != v for i, v in edits.items()))
        for parent, new in edits.items():
            state[parent] = new
        values = state.copy()
        for fn, parents in nodes:
            value = fn(*(values[p] for p in parents))
            assert _value(value)
            values.append(value)
        answer = tuple(values[t] for t in targets)
        assert answer == oracle(state), index
        if index and changes[-1] == 0:
            assert answer == outputs[-1]
        outputs.append(answer)
    return outputs, changes


def main():
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    for seed in (1, 2):
        batch = workload.cases(seed)
        assert type(batch) is dict and list(batch) == ["m-transfer-forecasts", "m-hub-traffic"]
        for name, case in batch.items():
            _validate(case)
            initial, nodes, targets, frames = case
            if name == "m-transfer-forecasts":
                assert max(map(len, frames)) <= 4
                results, changes = _replay(case, _transit_oracle(seed))
                # Two terminal suspensions, seven frames each, three starts.
                assert sum(row.count(None) for row in results) == 42
            else:
                assert min(map(len, frames[1:])) > len(initial) // 2
                results, changes = _replay(case, _road_oracle(seed))
                for i, row in enumerate(results):
                    assert None not in row[:9]
                    assert row[9:].count(None) == int(28 <= i < 32)
                    assert all(y is None or x <= y for x, y in zip(row[:9], row[9:]))
            changed = sum(a != b for a, b in zip(results, results[1:]))
            assert changed > 0
            print(seed, name, len(initial), "inputs,", len(nodes), "nodes,",
                  len(targets), "targets,", len(frames), "frames,",
                  len(nodes) * len(frames), "checked callbacks")
            print("  inputs changed per update", min(changes), "to", max(changes),
                  "| different output tuples on", changed, "of", len(changes), "updates")
    print("All checks passed.")


if __name__ == "__main__":
    main()
