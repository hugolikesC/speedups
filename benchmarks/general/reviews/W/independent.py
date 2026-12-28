"""Ordered conjunctions with a second budget for known integer check costs."""

from collections import Counter
from itertools import product


class Memo:
    """Shared scalar memoization, optionally moving a high-coverage test first."""

    def __init__(self, rules, widths, front=False):
        self.c = Counter()
        self.rules = rules
        if front:
            uses = Counter(p for row in rules for p in row)
            self.c['setup'] = 2 * sum(map(len, rules))
            ranked = []
            for row in rules:
                if row:
                    best = row[0]
                    for p in row:
                        if uses[p] * widths[best] > uses[best] * widths[p]:
                            best = p
                    if best != row[0]:
                        self.c['copied'] += len(row)
                        row = (best,) + tuple(p for p in row if p != best)
                ranked.append(row)
            self.rules = tuple(ranked)

    def start(self, check):
        self.check = check
        self.answers = {}
        self.values = {}

    def one(self, i):
        c = self.c
        c['lookups'] += 1
        answer = self.answers.get(i)
        if answer is None:
            answer = True
            for p in self.rules[i]:
                c['visits'] += 1
                c['lookups'] += 1
                value = self.values.get(p)
                if value is None:
                    self.values[p] = value = self.check(p)
                    c['writes'] += 1
                if not value:
                    answer = False
                    break
            self.answers[i] = answer
            c['writes'] += 1
        return answer

    def ask(self, ids):
        return tuple(self.one(i) for i in ids)


class Masks:
    """Modes are plain masks, the reviewed pacing rule and the cost cap."""

    def __init__(self, rules, widths, mode='cap'):
        self.rules = rules
        self.c = Counter()
        self.masks = []
        for row in rules:
            bits = 0
            for p in row:
                bits |= 1 << p
                self.c['setup'] += 1
            self.masks.append(bits)
        self.last = None if mode == 'plain' else [None] * len(rules)
        self.widths = widths if mode == 'cap' else None
        self.wait = 0
        self.hit = False

    def start(self, check):
        self.check = check
        self.good = self.bad = 0
        self.ordinary = self.extra = 0
        if self.hit:
            self.wait = 0
        self.hit = False

    def test(self, p):
        self.c['writes'] += 1
        if self.check(p):
            self.good |= 1 << p
            return True
        self.bad |= 1 << p
        return False

    def permit(self, p, h):
        if self.widths is None:
            return True
        # The baseline must reach the still-unseen ordinary check p.
        proposed = self.extra + self.widths[h]
        if proposed > (self.ordinary + self.widths[p] + 3) // 4:
            self.c['denied'] += 1
            return False
        self.extra = proposed
        return True

    def one(self, i):
        c = self.c
        mask = self.masks[i]
        c['lookups'] += 1
        failed = self.bad & mask
        if failed:
            if self.last is not None:
                self.last[i] = failed.bit_length() - 1
                c['edits'] += 1
            return False
        c['lookups'] += 1
        if mask & self.good == mask:
            return True
        eligible = self.last is not None
        for p in self.rules[i]:
            c['visits'] += 1
            c['lookups'] += 1
            if self.good & (1 << p):
                continue
            if eligible and not self.wait:
                eligible = False
                c['hints'] += 1
                h = self.last[i]
                if h is not None and h != p:
                    c['lookups'] += 1
                    if not self.good & (1 << h) and self.permit(p, h):
                        c['probes'] += 1
                        self.wait = 4
                        self.hit = not self.test(h)
                        if self.hit:
                            return False
                        c['misses'] += 1
                        self.last[i] = None
                        c['edits'] += 1
            if self.wait:
                self.wait -= 1
            if self.widths is not None:
                self.ordinary += self.widths[p]
            if not self.test(p):
                if self.last is not None:
                    self.last[i] = p
                    c['edits'] += 1
                return False
        return True

    def ask(self, ids):
        return tuple(self.one(i) for i in ids)


def batches(n, t):
    order = tuple((13 * j + 7 * t) % n for j in range(n))
    return (), order[:1], order[1:17] + order[:1], order[17:] + order[:3]


def cases():
    # One of six grade families qualifies. Every family shares its final test.
    rules = tuple(tuple(range(i * 4, i * 4 + 4)) + (192 + i // 8,)
                  for i in range(48))
    yield 'family', rules, (1,) * 198, tuple(
        (set(range(192, 198)) - {192 + (t // 4) % 6}, batches(48, t))
        for t in range(32))

    # Equal incidence, overlapping windows and slowly moving defects.
    rules = tuple(tuple((i + j) % 48 for j in range(8)) for i in range(48))
    yield 'rings', rules, (1,) * 48, tuple(
        (set(range(8 + t // 8, 48, 8)), batches(48, t)) for t in range(32))

    # Two long channels veto a broad request. Later short checks also fail.
    rules = tuple((i, 64 + i // 32) for i in range(64))
    warm = (({64, 65}, (tuple(range(64)),)),)
    yield 'costly', rules, (1,) * 64 + (256, 256), warm + tuple(
        ({i, 64, 65}, ((i,),)) for i in range(64))

    # A persisting late veto really is useful, even at twice the unit cost.
    rules = tuple(tuple(range(8 * i, 8 * i + 8)) + (256 + i,) for i in range(32))
    yield 'useful', rules, (1,) * 256 + (2,) * 32, tuple(
        (set(range(256, 288)), batches(32, t)) for t in range(16))


class Panel:
    """Each check sums its complete immutable measurement window."""

    def __init__(self, data, c):
        self.data = data
        self.c = c
        self.seen = set()
        self.work = 0

    def __call__(self, p):
        assert p not in self.seen
        self.seen.add(p)
        self.c['calls'] += 1
        total = 0
        for x in self.data[p]:
            total += x
            self.work += 1
            self.c['samples'] += 1
        return total >= 0


def replay(rules, widths, frames):
    plans = {'memo': Memo(rules, widths), 'front': Memo(rules, widths, True),
             'plain': Masks(rules, widths, 'plain'),
             'paced': Masks(rules, widths, 'paced'), 'cap': Masks(rules, widths)}
    saved = []
    for t, (failed, groups) in enumerate(frames):
        data = tuple(((-t - 1 if p in failed else t + 1),) * w
                     for p, w in enumerate(widths))
        checks = {name: Panel(data, plan.c) for name, plan in plans.items()}
        for name, plan in plans.items():
            plan.start(checks[name])
        required = set()
        for ids in groups:
            expected = tuple(all(p not in failed for p in rules[i]) for i in ids)
            for i in ids:
                for p in rules[i]:
                    required.add(p)
                    if p in failed:
                        break
            for name, plan in plans.items():
                result = plan.ask(ids)
                assert result == expected and type(result) is tuple
                assert all(type(x) is bool for x in result)
                saved.append((result, expected))
                plan.c['answers'] += len(ids)
            b = len(required)
            cost = sum(widths[p] for p in required)
            assert checks['memo'].seen == required
            assert checks['plain'].seen <= required
            for name in ('paced', 'cap'):
                assert len(checks[name].seen) <= b + (b + 3) // 4
            assert checks['cap'].work <= cost + (cost + 3) // 4
    totals = {name: plan.c for name, plan in plans.items()}
    del plan, plans
    assert all(value == wanted for value, wanted in saved)
    return totals


def main():
    columns = ('answers setup copied calls samples visits lookups writes '
               'hints edits probes misses denied').split()
    print('case plan', *columns)
    for name, rules, widths, frames in cases():
        totals = replay(rules, widths, frames)
        for method, c in totals.items():
            print(name, method, *(c[k] for k in columns))

    rows = ((), (0,), (1,), (0, 1), (1, 0))
    bad = (set(), {0}, {1}, {0, 1})
    count = 0
    for rules in product(rows, repeat=2):
        for costs in product((1, 9), repeat=2):
            for a, b in product(bad, repeat=2):
                replay(rules, costs, ((a, ((), (0,), (1,), (1, 0, 0))),
                                      (b, ((1,), (0,), (), (0, 1, 1)))))
                count += 1
    print('small cases passed', count)


if __name__ == '__main__':
    main()
