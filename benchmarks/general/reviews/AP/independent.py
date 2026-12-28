"""Bounded stage memoization for packing reports. Optional black-box comparison."""

from collections import Counter
from itertools import product
import sys


class Stage:
    """FIFO for a pure (bytes, bytes) -> bytes stage, with explicit key checks."""

    def __init__(self, compute, stats, slots=1, budget=320):
        self.compute, self.stats = compute, stats
        self.slots, self.budget = slots, budget
        self.entries = []
        self.used = 0

    def equal(self, a, b):
        self.stats['checks'] += 1
        if len(a) != len(b):
            return False
        self.stats['comparison_bound'] += len(a)
        return a == b

    def __call__(self, version, payload):
        s = self.stats
        for v, p, result in self.entries:
            if self.equal(version, v) and self.equal(payload, p):
                s['hits'] += 1
                return result
        result = self.compute(version, payload)
        size = len(version) + len(payload) + len(result)
        if not self.slots or size > self.budget:
            s['declines'] += 1
            return result
        while len(self.entries) >= self.slots or self.used + size > self.budget:
            v, p, old = self.entries.pop(0)
            self.used -= len(v) + len(p) + len(old)
            s['drops'] += 1
        self.entries.append((version, payload, result))
        self.used += size
        s['stores'] += 1
        s['peak'] = max(self.used, s['peak'])
        return result


def pack(version, items, stats):
    """Maximize value under capacity. Equal values prefer the smaller bit mask."""
    capacity = version[0]
    best = [(0, 0)] * (capacity + 1)
    cells = writes = 0
    for i in range(0, len(items), 2):
        weight, value = items[i], items[i + 1]
        bit = 1 << (i // 2)
        for room in range(capacity, weight - 1, -1):
            old, mask = best[room - weight]
            cells += 1
            if old + value > best[room][0]:
                best[room] = old + value, mask | bit
                writes += 1
    score, chosen = best[-1]
    stats['solves'] += 1
    stats['init'] += len(best)
    stats['cells'] += cells
    stats['updates'] += writes
    return score.to_bytes(2, 'big') + chosen.to_bytes(4, 'big')


def jobs(case):
    # Each job receives a newly materialized manifest. No index construction.
    for t in range(48):
        change = t if case == 'unique' else 8 * (t % 2) if case == 'two' else 0
        stamp = t if case in ('reissue', 'unique') else 0
        label = t if case == 'labels' else 0
        items = bytearray()
        for i in range(31):
            items.extend((2 + (i * 7) % 11, 1 + (i * 13) % 29))
        items.extend((1, 80 + change))
        yield bytes([64]), (bytes([stamp]), bytes(items)), bytes([label])


def project(resolve):
    """Use only when stamps cannot affect the result or read path."""
    def read(role):
        return b'', resolve(role)[1]
    return read


def run(stream, policy, last=None):
    s = Counter()

    def solve(version, items):
        return pack(version, items, s)

    stage = solve
    if policy in ('stage1', 'stage2'):
        stage = Stage(solve, s, slots=int(policy[-1]))

    def build(version, read):
        plan = stage(version, read(b'I'))
        band = int.from_bytes(plan[:2], 'big') // 8
        label = read(bytes([84, band]))
        s['joins'] += 1
        return plan + label

    lane = last(build) if policy in ('trace', 'project') else None
    saved = []
    for version, record, label_id in stream:
        calls = []

        def resolve(role):
            calls.append(role)
            if role == b'I':
                return record
            assert len(role) == 2 and role[0] == 84
            return b'0', role[1:] + label_id

        if lane is None:
            answer = build(version, lambda key: resolve(key)[1])
        else:
            lookup = project(resolve) if policy == 'project' else resolve
            answer = lane.apply(version, lookup)
        s['reads'] += len(calls)
        band = int.from_bytes(answer[:2], 'big') // 8
        assert calls == [b'I', bytes([84, band])]
        assert answer[-2:] == bytes([band]) + label_id
        saved.append((tuple(calls), answer))
    if lane is not None:
        s.update(lane.stats)
    if policy == 'project':
        s['projected'] = s['reads']
    return saved, s


def small_oracle():
    # Compare the recurrence and tie rule to enumeration of every subset.
    count = 0
    for items in product(((1, 2), (2, 3), (2, 4)), repeat=5):
        raw = bytes(x for pair in items for x in pair)
        for capacity in range(9):
            best = 0, 0
            for mask in range(32):
                weight = value = 0
                for i, (w, v) in enumerate(items):
                    if mask >> i & 1:
                        weight += w
                        value += v
                if weight <= capacity:
                    best = max(best, (value, -mask))
            answer = pack(bytes([capacity]), raw, Counter())
            assert answer == best[0].to_bytes(2, 'big') + (-best[1]).to_bytes(4, 'big')
            count += 1
    print('subset oracle', count)


def switching(last):
    """Only the branch selected on the current job exists."""
    def build(version, read):
        key = read(version)
        return read(key) + read(version) + read(key)

    count = 0
    for wrapped in (False, True):
        for budget in (12, 320):
            lane = last(build, budget=budget)
            saved = []
            for j in range(96):
                version = b'X' if (j // 19) % 2 else b'Y'
                key = b'A' if (j // 7) % 2 else b'B'
                value = bytes([j // 13]) * (400 if j % 31 == 0 else 1)
                rows = {version: (bytes([(j // 3) % 5]), key), key: (b'0', value)}
                calls = []

                def resolve(role):
                    calls.append(role)
                    return rows[role]

                result = lane.apply(version, project(resolve) if wrapped else resolve)
                assert calls == [version, key, version, key]
                saved.append((result, value + key + value))
                count += 1
            del lane
            assert all(got == expected for got, expected in saved)
    print('switching jobs', count)


def main(last=None):
    small_oracle()
    fields = ('reads solves init cells updates joins hits checks comparison_bound '
              'log_slots replayed stores drops declines bypass peak projected').split()
    policies = ['direct', 'stage1', 'stage2']
    if last is not None:
        switching(last)
        policies += ['trace', 'project']
    print('case policy', *fields)
    for case in ('steady', 'reissue', 'labels', 'two', 'unique'):
        stream = tuple(jobs(case))
        expected = None
        for policy in policies:
            saved, stats = run(stream, policy, last)
            # All lanes are out of scope. Compare full calls and retained bytes.
            if expected is None:
                expected = saved
                if case == 'two':
                    assert len({roles for roles, _ in expected}) == 2
            assert len(saved) == 48 and saved == expected
            assert all(type(x) is bytes and len(x) == 8 for _, x in saved)
            assert stats['reads'] == 96 and stats['peak'] <= 320
            assert stats['solves'] + stats['hits'] == 48
            print(case, policy, *(stats[name] for name in fields))


if __name__ == '__main__':
    if sys.argv[1:] == ['--with-trace']:
        from experiment import Last
        main(Last)
    else:
        main()
