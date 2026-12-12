"""Structural validation, independent production oracles and deterministic replay."""
import json
from hashlib import sha256

if __package__:
    from .workload import cases
else:
    from workload import cases


# Ordered inputs, dependencies, targets, edit pairs and full value histories.
_TRACES = {
    "assembly-dispatch": (
        "8af2f2e147feb397cf62021739c71264178929ed6a04048dbaff1e95441efa18",
        "7752f0f4e66897ea93d62127df29c330a2e5437a6cdf5e0bb45dfd9720eea61a",
    ),
    "tea-replenishment": (
        "8e33c57d5315b51b385515349a5b873fbc2f5ea7ad4432af4dccc4666fb59314",
        "18c9d099ade5aefa5184d45e2562ce78c2d94f9cfdbb0baee02a4d51a6bbd5de",
    ),
}


def _dispatch(row):
    """Advance the shop clock one minute at a time, station by station."""
    assert len(row) == 347
    opening = list(row[:7])
    next_job = [0] * 7
    upstream = ((), (0,), (), (2,), (1, 3), (4,), (5,))
    ends = [[None] * 40 for _ in upstream]
    jobs = [row[i:i + 8] for i in range(27, len(row), 8)]
    assert all(all(job[:7]) for job in jobs)
    # Even doing all the work serially after all materials arrive gives a bound.
    limit = max(row[:27]) + sum(sum(job[:7]) for job in jobs)
    for minute in range(limit + 1):
        for station, parents in enumerate(upstream):
            job = next_job[station]
            if job == 40 or opening[station] > minute:
                continue
            if parents:
                if any(ends[p][job] is None or ends[p][job] > minute for p in parents):
                    continue
            elif row[7 + 2 * (job // 4) + station // 2] > minute:
                continue
            finish = minute + jobs[job][station]
            ends[station][job] = opening[station] = finish
            next_job[station] += 1
        if next_job[-1] == 40:
            break
    assert all(count == 40 for count in next_job)
    packed = ends[-1]
    delays = [max(0, finish - job[-1]) for finish, job in zip(packed, jobs)]
    return tuple(packed + delays + [sum(delays), 40 - delays.count(0)])


def _ledger(row):
    """Post actual withdrawals, then replenish one whole batch at a time."""
    assert len(row) == 324
    stock, reserve, batch = list(row[:20]), row[20:40], row[40:60]
    assert all(batch)
    plan = []
    for week in range(60, len(row), 44):
        for item, inbound in enumerate(row[week:week + 8], 12):
            stock[item] += inbound
        for offset, sales in enumerate(row[week + 8:week + 44]):
            stock[offset // 3] -= sales
        for item in range(20):
            quantity = 0
            while stock[item] < reserve[item]:
                stock[item] += batch[item]
                quantity += batch[item]
            plan.append(quantity)
            if item < 12:
                blend, size = divmod(item, 3)
                tins = quantity * (1 << size)
                stock[12 + blend] -= tins
                stock[16 + size] -= quantity
                stock[19] -= tins
    return tuple(plan + stock)


def _quantity(x):
    # These workloads use a strict subset of the allowed value types.
    return type(x) is int and 0 <= x < 2**63


def _validate(case):
    assert type(case) is tuple and len(case) == 4
    initial, nodes, targets, frames = case
    assert type(initial) is type(nodes) is type(targets) is tuple
    assert type(frames) is list and 36 <= len(frames) <= 160 and frames[0] == {}
    m, n = len(initial), len(nodes)
    assert 10 <= m <= 600 and 200 <= n <= 3000 and 1 <= len(targets) <= 160
    assert 20_000 <= n * len(frames) <= 120_000
    assert all(map(_quantity, initial))
    assert all(type(t) is int and 0 <= t < m + n for t in targets)
    required = set(targets)
    for j in reversed(range(n)):
        node = nodes[j]
        assert type(node) is tuple and len(node) == 2
        fn, parents = node
        assert callable(fn) and type(parents) is tuple
        assert all(type(p) is int and 0 <= p < m + j for p in parents)
        if m + j in required:
            required.update(parents)
    assert len(required) == m + n
    for edits in frames:
        assert type(edits) is dict
        for key, value in edits.items():
            assert type(key) is int and 0 <= key < m and _quantity(value)


def _structure(case):
    initial, nodes, targets, frames = case
    return initial, [deps for _, deps in nodes], targets, [list(e.items()) for e in frames]


def _evaluate(nodes, inputs):
    values = list(inputs)
    for fn, parents in nodes:
        value = fn(*(values[p] for p in parents))
        assert _quantity(value)
        values.append(value)
    return tuple(values)


def _exercise(case, replay, oracle):
    _validate(case)
    _validate(replay)
    shape = _structure(case)
    assert _structure(replay) == shape
    initial, nodes, targets, frames = case
    inputs = list(initial)
    history, changed, affected = [], [], []
    changed_nodes = 0
    previous = None
    for edits in frames:
        if history:
            changed.append(sum(inputs[k] != v for k, v in edits.items()))
        for k, v in edits.items():
            inputs[k] = v
        values = _evaluate(nodes, inputs)
        output = tuple(values[t] for t in targets)
        assert output == oracle(inputs)
        if history:
            affected.append(sum(a != b for a, b in zip(output, previous)))
            changed_nodes += sum(values[i] != history[-1][i] for i in range(len(initial), len(values)))
            assert changed[-1] or not affected[-1]
        previous = output
        history.append(values)

    # Reconstruct equal inputs, reverse the frame order and check every node.
    for values in reversed(history):
        rebuilt = tuple(int(str(x)) for x in values[:len(initial)])
        assert _evaluate(replay[1], rebuilt) == values
    assert _structure(case) == _structure(replay) == shape
    if oracle is _dispatch:
        assert max(changed) == 2
        assert min(affected) == 0 and max(affected) > 0
    else:
        assert min(changed) > 180 and min(affected) > 0
    trace = json.dumps([shape, history], separators=(",", ":")).encode("ascii")
    print(f"{len(initial)} inputs, {len(nodes)} nodes, {len(targets)} targets, {len(frames)} frames")
    print(f"changed inputs {min(changed)}..{max(changed)}, changed targets {min(affected)}..{max(affected)}")
    print(f"{changed.count(0)} repeat reports, {affected.count(0) - changed.count(0)} absorbed edits, "
          f"{changed_nodes}/{len(nodes) * len(affected)} changed node values")
    return sha256(trace).hexdigest()


def check():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    oracles = {"assembly-dispatch": _dispatch, "tea-replenishment": _ledger}
    for seed in (1, 2):
        data, replay = cases(seed), cases(seed)
        assert type(data) is type(replay) is dict
        assert data.keys() == replay.keys() == oracles.keys()
        for name, oracle in oracles.items():
            print(f"seed {seed}  {name}")
            digest = _exercise(data[name], replay[name], oracle)
            assert digest == _TRACES[name][seed - 1], digest
            print(digest)


if __name__ == "__main__":
    check()
