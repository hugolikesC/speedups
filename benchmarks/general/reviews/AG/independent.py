"""Run with an optional directory containing the reviewed experiment.py."""

from collections import Counter
import sys


class Policy:
    def __init__(self, n):
        self.n = n
        self.c = Counter()

    def scan(self, test, low, high):
        self.c['scans'] += 1
        for i in range(low, high):
            if not test(i):
                return i
        return high

    def __call__(self, test):
        return self.scan(test, 0, self.n) == self.n


class HotPair(Policy):
    """Independent baseline. Move a found blocker ahead of the other one."""

    def __init__(self, n):
        super().__init__(n)
        self.recent = self.older = n
        self.c['slots'] = 2

    def __call__(self, test):
        a, b = self.recent, self.older
        self.c['reads'] += 2
        for p in (a, b):
            if p < self.n:
                self.c['probes'] += 1
                if not test(p):
                    if p == b:
                        self.recent, self.older = b, a
                        self.c['writes'] += 2
                    return False
        self.c['scans'] += 1
        for p in range(self.n):
            self.c['membership'] += 1
            if p != a and p != b and not test(p):
                self.recent, self.older = p, a
                self.c['writes'] += 2
                return False
        return True


class Predict(Policy):
    """No weights models the original. Otherwise debit positive work risk."""

    def __init__(self, n, weights=None, guard=3, budget=64):
        super().__init__(n)
        self.g, self.h = min(guard, n), budget
        self.weights = weights
        self.prev, self.credit = n, 0
        self.edge = [0] * (n + 1)
        self.c['slots'] = n + 1
        self.cap, self.next_cost = budget, 1
        if weights is not None and self.g < n:
            first = weights[:self.g + 1]
            self.c['setup_weights'] = len(first)
            self.cap = budget * sum(first)
            self.next_cost = first[-1]

    def __call__(self, test):
        g, n, c = self.g, self.n, self.c
        if self.scan(test, 0, g) < g:
            return False
        if g == n:
            return True

        state = self.prev
        p = self.edge[state]
        c['reads'] += 1
        c['context'] += 1
        debit = 0
        ready = g < p < n and self.credit >= self.h
        if ready:
            cost = 1
            if self.weights is not None:
                c['weight_reads'] += 1
                cost = self.weights[p]
            ready = self.credit >= self.h * cost
        if ready:
            c['probes'] += 1
            if not test(p):
                c['hits'] += 1
                charge = self.h * max(0, cost - self.next_cost)
                if charge:
                    self.credit -= charge
                    c['updates'] += 1
                self.prev = p
                return False
            stop = self.scan(test, g, p)
            if stop < p:
                debit = self.h * cost
            else:
                stop = self.scan(test, p + 1, n)
        else:
            stop = self.scan(test, g, n)

        if debit or self.credit < self.cap:
            self.credit = min(self.cap, self.credit - debit + min(stop + 1, n))
            c['updates'] += 1
        if stop != p:
            self.edge[state] = stop if p == -stop else -stop
            c['writes'] += 1
        self.prev = stop
        return stop == n


def roster(t, bad, weights):
    # Signed staff-hour changes. Finish each team at a specified net margin.
    row = []
    for i, size in enumerate(weights):
        xs = tuple((t + 7 * i + 3 * j) % 11 - 5 for j in range(size - 1))
        margin = (-1 if i in bad else 1) * (1 + (i + t) % 3)
        row.append(xs + (margin - sum(xs),))
    return tuple(row)


def run(name, weights, patterns, original=None, guard=3, budget=64):
    n = len(weights)
    base, rival = Policy(n), HotPair(n)
    model = Predict(n, None, guard, budget)
    priced = Predict(n, weights, guard, budget)
    lanes = (base, rival, model, priced)
    saved = []
    truth = []
    total = 0
    loss = [0, 0]
    if original:
        reference = original(lambda row, i: observe(i), n, guard, budget)

    for t, bad in enumerate(patterns):
        row = roster(t, bad, weights)
        truth.append(not bad)
        total += sum(weights)
        replies = []

        def observe(i):
            trace.append(i)
            return sum(row[i]) >= 0

        for lane in lanes:
            trace = []
            answer = lane(observe)
            assert answer is truth[-1] and len(trace) == len(set(trace))
            assert all(0 <= i < n for i in trace)
            replies.append(answer)
            calls, work = len(trace), sum(weights[i] for i in trace)
            lane.c['calls'] += calls
            lane.c['terms'] += work
            if lane is base:
                d, direct = calls, work
            if lane is model or lane is priced:
                assert calls <= min(n, d + 1)
                assert (guard + 1) * (calls - d) <= d
                extra = max(0, calls - d)
                if lane is priced:
                    assert work <= 2 * direct
                    extra = max(extra, work - direct)
                j = int(lane is priced)
                loss[j] += extra
                assert 0 <= lane.credit <= lane.cap
                assert budget * loss[j] + lane.credit <= base.c['calls']
            if lane is model and original:
                expected_trace, trace = trace, []
                assert reference(row) is answer and trace == expected_trace
                assert (reference.credit, reference.previous, reference.follow) == (
                    model.credit, model.prev, model.edge)
        saved.append(tuple(replies))

    if name:
        print(name, len(truth), sum(truth), 'input terms', total, 'loss', loss)
        for label, engine in zip(('direct', 'pair', 'original', 'priced'), lanes):
            print(label, dict(engine.c))
        del engine
    if original:
        del reference
    del base, rival, model, priced, lanes, lane
    assert saved == [(value,) * 4 for value in truth]


def main(original=None):
    flat = (4,) * 64
    run('rota', flat, [(53,), (61,), (49,), (), (1,)] * 48, original)
    run('two', flat, [(53,), (61,)] * 96, original)
    run('pass', flat, [()] * 64, original)
    for cost, early in ((3, 3), (256, 7)):
        weights = (1,) * 63 + (cost,)
        run('hidden-' + str(cost), weights, [(63,)] * 3 + [(early, 63)] * 512, original)
    run('late', weights, [(63,)] * 515, original)
    run('wrong', weights, [(63,), (63,), (63,), (3,)] * 64, original)

    # Ordered pairs of all failure sets, including the empty set.
    for n in range(6):
        masks = [tuple(i for i in range(n) if bits >> i & 1)
                 for bits in range(1 << n)]
        for g in range(n + 2):
            run('', tuple((i % 3) + 1 for i in range(n)),
                (x for a in masks for b in masks for x in (a, b)),
                original, guard=g, budget=3)
    print('OK')


if __name__ == '__main__':
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        from experiment import GuardedAll
        main(GuardedAll)
    else:
        main()
