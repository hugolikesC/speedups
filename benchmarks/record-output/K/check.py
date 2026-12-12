"""Validate the snapshot contract and the two simulated processes."""
from collections import Counter
import json

from workload import cases


def _wire(value):
    text = json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return (text + "\n").encode("ascii")


def _signature(streams):
    # Preserve input order and explicit version numbers as well as payload bytes.
    return [(name, [_wire([list(t.items()), list(v.items())]) for t, v in frames])
            for name, frames in streams.items()]


def _fresh(obj, containers):
    # Keep the object alive. Sharing immutable scalars is fine.
    assert id(obj) not in containers, "mutable container reused"
    containers[id(obj)] = obj


def _payload(obj, containers, depth=0):
    if type(obj) in (list, dict):
        assert depth < 32
        _fresh(obj, containers)
        if type(obj) is dict:
            assert all(type(k) is str for k in obj)
            obj = obj.values()
        for child in obj:
            _payload(child, containers, depth + 1)
    elif type(obj) is int:
        assert abs(obj) <= 10**18
    else:
        assert obj is None or type(obj) in (str, bool)


def _validate(frames, containers):
    assert type(frames) is list and 12 <= len(frames) <= 36
    _fresh(frames, containers)
    encoded, previous, returned = {}, set(), set()
    size = returns = 0
    for pair in frames:
        assert type(pair) is tuple and len(pair) == 2
        table, values = pair
        assert type(table) is dict and 30 <= len(table) <= 300
        assert type(values) is dict
        _fresh(table, containers)
        _fresh(values, containers)
        assert all(type(k) is str and type(v) is int and v >= 0 for k, v in table.items())
        active = set(table.values())
        assert active == set(values)
        back = (active - previous).intersection(encoded)
        returns += len(back)
        returned.update(back)
        for version, payload in values.items():
            assert type(version) is int and version >= 0
            _payload(payload, containers)
            data = _wire(payload)
            assert encoded.setdefault(version, data) == data, "payload changed for a known ID"
        previous = active
        size += len(_wire([[k, values[table[k]]] for k in sorted(table)]))
    assert returned and 60 * 1024 <= size and 5 * size <= 7 * 1024**2
    return size, returns, returned


def _rollout(frames, returned):
    first = frames[0][0]
    assert len(frames) == 33 and len(first) == 72
    assert sorted(Counter(first.values()).values()) == [8] * 9
    groups = {name.rsplit("/", 1)[0] for name in first}
    assert len(groups) == 9
    upgraded, drain_ids = set(), set()
    for i in range(1, len(frames), 4):
        before, old = frames[i - 1]
        draining, stopped = frames[i]
        offline, _ = frames[i + 1]
        ready, profiles = frames[i + 2]
        assert ready.keys() == draining.keys() == first.keys()
        changed = {k for k in before if before[k] != draining[k]}
        assert len(changed) == 9 and changed.isdisjoint(upgraded)
        assert {k.rsplit("/", 1)[0] for k in changed} == groups
        assert offline == {k: before[k] for k in before if k not in changed}
        assert all(ready[k] == v for k, v in offline.items())
        for k in changed:
            original = old[before[k]]
            assert original["release"] == 7 and original["accepting"] is True
            assert stopped[draining[k]] == dict(original, accepting=False, reason="upgrade")
            assert profiles[ready[k]] == dict(original, release=8)
            drain_ids.add(draining[k])
        upgraded.update(changed)
        assert frames[i + 2] == frames[i + 3]
    assert upgraded == first.keys() and drain_ids == returned


def _dispatch(frames, returned):
    assert len(frames) == 24
    last, prior, retries = {}, {}, set()
    for tick, (table, values) in enumerate(frames):
        assert len(table) == len(values) == 96
        for ticket, card in values.items():
            assert type(card) is list and len(card) == 2
            assert type(card[0]) is int and card[0] == ticket
            assert type(card[1]) is int and 1 <= card[1] <= 64
        for lane in ("preview", "export", "index", "archive"):
            running = [table[f"{lane}/worker/{i:02d}"] for i in range(1, 7)]
            waiting = [table[f"{lane}/waiting/{i:02d}"] for i in range(1, 19)]
            if tick:
                workers, queue = prior[lane]
                promoted = [new for old, new in zip(workers, running) if old != new]
                n = len(promoted)
                assert 2 <= n <= 6 and set(promoted) == set(queue[:n])
                assert waiting[:-n] == queue[n:]
                for position, job in enumerate(waiting[-n:]):
                    if job in last:
                        assert position == 0 and job not in retries
                        assert last[job] == (tick - 3, lane, "worker")
                        retries.add(job)
            for job in running:
                last[job] = tick, lane, "worker"
            for job in waiting:
                last[job] = tick, lane, "waiting"
            prior[lane] = running, waiting
    assert retries == returned


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    held, containers = {}, {}
    for seed in (1, 2):
        streams = cases(seed)
        assert type(streams) is dict
        assert list(streams) == ["worker-pool-rollout", "job-queue-turnover"]
        held[seed] = streams, _signature(streams)
        for (name, frames), check in zip(streams.items(), (_rollout, _dispatch)):
            size, returns, ids = _validate(frames, containers)
            check(frames, ids)
            print(f"seed {seed}  {name}  {size} bytes  {returns} returns across {len(ids)} IDs")
    for seed, (original, signature) in held.items():
        assert _signature(cases(seed)) == signature == _signature(original)


if __name__ == "__main__":
    main()
