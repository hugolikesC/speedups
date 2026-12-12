"""Validate the generated graphs and replay every frame from all current inputs."""
from collections import Counter


def _require(ok, message):
    if not ok:
        raise AssertionError(message)


def _value(v):
    if v is None:
        return
    if type(v) is int:
        _require(-(1 << 63) <= v < (1 << 63), "integer outside signed 64-bit range")
        return
    _require(type(v) in (str, bytes), "invalid value type")
    data = v.encode("utf-8", "surrogatepass") if type(v) is str else v
    _require(len(data) < 4096, "payload must be under 4 KiB")


def _indices(items, limit):
    return type(items) is tuple and all(type(i) is int and 0 <= i < limit for i in items)


def replay(case):
    """Check one workload case and return the full ordered target tuple per frame."""
    _require(type(case) is tuple and len(case) == 4, "invalid case")
    initial, nodes, targets, frames = case
    _require(type(initial) is tuple and 10 <= len(initial) <= 600, "input count")
    _require(type(nodes) is tuple and 200 <= len(nodes) <= 3000, "node count")
    _require(type(frames) is list and 36 <= len(frames) <= 160, "frame count")
    _require(20_000 <= len(nodes) * len(frames) <= 120_000, "full evaluation count")
    m = len(initial)
    _require(_indices(targets, m + len(nodes)) and 1 <= len(targets) <= 160, "targets")
    for v in initial:
        _value(v)
    for i, node in enumerate(nodes, m):
        _require(type(node) is tuple and len(node) == 2 and callable(node[0])
                 and _indices(node[1], i), f"invalid node or parent at {i}")

    # Descending index order visits all dependents before each parent.
    live = set(targets)
    for j in reversed(range(len(nodes))):
        if m + j in live:
            live.update(nodes[j][1])
    _require(len(live) == m + len(nodes), "an input or computation is unreachable")

    inputs, outputs = list(initial), []
    for t, edits in enumerate(frames):
        _require(type(edits) is dict and (t or not edits), "expected dict edits starting with {}")
        for i, v in edits.items():
            _require(type(i) is int and 0 <= i < m, f"invalid edit index at frame {t}")
            _value(v)
            inputs[i] = v
        values = inputs.copy()
        for fn, parents in nodes:
            args = tuple(values[i] for i in parents)
            v = fn(*args)
            _value(v)
            again = fn(*args)
            if type(v) is not type(again) or v != again:
                raise AssertionError(f"unstable callback at frame {t}, node {len(values)}")
            values.append(v)
        outputs.append(tuple(values[i] for i in targets))
    return outputs


def _typed(values):
    # Compare types before values, including under Python's -bb option.
    return tuple((type(v), v) for v in values)


def _signature(case):
    initial, nodes, targets, frames = case
    return (_typed(initial), tuple(parents for _, parents in nodes), targets,
            tuple((tuple(edits), _typed(edits.values())) for edits in frames))


def _states(case, answers):
    _require(len(case[3]) == len(answers), "missing answers")
    current = case[0]
    for t, (edits, result) in enumerate(zip(case[3], answers)):
        previous, current = current, list(current)
        for i, v in edits.items():
            current[i] = v
        yield t, previous, current, edits, result


def _downstream(case):
    # One bit per computation. A join counts once even on several paths.
    initial, nodes, _, _ = case
    m = len(initial)
    masks = [0] * (m + len(nodes))
    for j in reversed(range(len(nodes))):
        branch = masks[m + j] | (1 << j)
        for parent in nodes[j][1]:
            masks[parent] |= branch
    return [mask.bit_count() for mask in masks[:m]]


def _depots(case, answers):
    _require(tuple(map(len, case)) == (444, 576, 144, 112), "depot dimensions")
    _require(_downstream(case) == [48] * 12 + [9] * 432, "depot coverage")
    for t, previous, state, edits, result in _states(case, answers):
        _require(len(edits) <= 2, "expected sparse updates")
        if len(edits) == 2:
            a, b = sorted(edits)
            _require(a >= 12 and a % 3 == 0 and b == a + 1, "wrong dispatch record")
            _require(0 <= previous[a] - state[a] == previous[b] - state[b] <= 5,
                     "dispatch stock and reservation quantities disagree")
            _require(result == answers[t - 1], "dispatch changed unreserved quantities")
        expected = []
        for sku, floor in enumerate(state[:12]):
            base = 12 + sku * 36
            balances = []
            for i in range(base, base + 36, 3):
                stock, reserved, held = state[i:i + 3]
                _require(0 <= held <= stock and reserved >= 0, "invalid depot record")
                balances.append(stock - (reserved + held + floor))
            # Compute national figures directly, without using the regional totals.
            for group in (balances[:4], balances[4:8], balances[8:], balances):
                free = sum(x for x in group if x > 0)
                expected.extend((free, max(0, *group), free - sum(group)))
        _require(result == tuple(expected), f"depot totals at frame {t}")


def _bundles(case, answers):
    from workload import COMMON, PROJECTS, SIZES

    _require(tuple(map(len, case)) == (108, 336, 120, 80), "workshop dimensions")
    _require(_downstream(case) == [126] * 12 + [21] * 96, "supply bin coverage")
    names = COMMON + tuple(name for _, parts in PROJECTS for name, _ in parts)
    _require(len(set(names)) == 36, "each physical bin needs a distinct name")

    # Assemble each recipe one student at a time. The carton also takes a label.
    offers, by_order = [], {}
    for size in SIZES:
        for _, parts in PROJECTS:
            kit = Counter(dict.fromkeys(COMMON, 0))
            kit["label"] += 1
            for seat in range(size):
                kit.update(("label", "bag", "wipe", "wipe"))
                if seat % 2 == 0:
                    kit["table-mat"] += 1
                kit.update(dict(parts))
            offers.append(kit)
            first = parts[0][0]
            by_order[first, kit[first]] = kit

    peak = Counter()
    for kit in offers[-len(PROJECTS):]:
        peak.update(kit)
    lots = {}
    refresh = {i for i in range(len(case[0])) if i % 3 != 2}
    for t, previous, state, edits, result in _states(case, answers):
        _require(not t or edits.keys() == refresh, "expected all stock and booking fields")
        committed = dict(zip(names, state[1::3]))
        booked = Counter()
        for _, parts in PROJECTS:
            first = parts[0][0]
            booked.update(by_order[first, committed[first]])
        _require(booked == committed, "reservations disagree with classroom orders")
        free = {}
        for i, name in enumerate(names):
            stock, used, buffer = state[3 * i:3 * i + 3]
            day = peak[name]
            threshold = day if name in COMMON else day * 3 // 2
            _require(0 <= used <= day <= threshold <= stock and buffer == day // 4,
                     "invalid bin record")
            if t:
                remaining = previous[3 * i] - previous[3 * i + 1]
                delivery = stock - remaining
                if remaining < threshold:
                    minimum = day if name in COMMON else 2 * day
                    _require(minimum <= delivery < minimum + day
                             and lots.setdefault(name, delivery) == delivery, "wrong lot")
                else:
                    _require(delivery == 0, "delivery above reorder point")
            free[name] = max(stock - (used + buffer), 0)
        for j, kit in enumerate(offers):
            count, limit, badge = result[3 * j:3 * j + 3]
            _require(count >= 0 and all(count * n <= free[k] for k, n in kit.items()),
                     f"infeasible quote at frame {t}")
            # One more kit must be impossible. The first blocking bin breaks ties.
            blockers = [k for k, n in kit.items() if (count + 1) * n > free[k]]
            _require(blockers and blockers[0] == limit, f"wrong limiting bin at frame {t}")
            label = "ready" if count >= 3 else "low" if count else "sold out"
            _require(badge == label, f"wrong availability label at frame {t}")


def main():
    from workload import cases

    checks = {"depot-balances": _depots, "workshop-bundles": _bundles}
    for seed in (1, 2):
        first, second = cases(seed), cases(seed)
        for batch in (first, second):
            _require(type(batch) is dict and tuple(batch) == tuple(checks), "case names or order")
        for name in first:
            a, b = first[name], second[name]
            left, right = replay(a), replay(b)
            checks[name](a, left)
            _require(_signature(a) == _signature(b), f"{name} graph or edits changed")
            _require(list(map(_typed, left)) == list(map(_typed, right)),
                     f"{name} output changed on regeneration")
            changes = sum(old[k] != new[k] for _, old, new, edits, _ in _states(a, left)
                          for k in edits)
            same = sum(x == y for x, y in zip(left, left[1:]))
            print(f"{name} seed {seed} passed with {changes} changed inputs "
                  f"and {same} unchanged answers")


if __name__ == "__main__":
    main()
