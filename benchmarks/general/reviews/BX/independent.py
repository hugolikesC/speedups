"""Compare exact incremental first matches on a rolling production plan."""

from itertools import product
from random import Random


class Search:
    """All engines share one predicate interface and the same position numbering."""

    def __init__(self, data, width, match):
        self.a, self.w, self.match = list(data), width, match
        self.n = len(data) - width + 1  # N for no match, -1 for unknown backup
        self.tests = self.scans = self.bounds = 0
        self.saves = self.drops = self.promotions = 0
        self.changes = self.summaries = self.selects = 0

    def test(self, j):
        self.tests += 1
        return self.match(self.a, j)

    def scan(self, start, stop):
        self.scans += 1
        for j in range(start, stop):
            if self.test(j):
                return j
        return self.n

    def dirty(self, i):
        self.bounds += 1
        return max(0, i - self.w + 1), min(self.n, i + 1)

    def setup(self):
        self.h = self.scan(0, self.n)

    def update(self, i):
        self.h = self.scan(0, self.n)

    def reply(self):
        return -1 if self.h == self.n else self.h


class Single(Search):
    """The original window rule, with its initial gate. Width at least two."""

    def setup(self):
        super().setup()
        self.bypass = self.n - self.w <= 32 or self.h < min(32, self.n)

    def update(self, i):
        if self.bypass:
            self.h = self.scan(0, self.n)
        elif i < self.h:
            lo, hi = self.dirty(i)
            self.h = min(self.h, self.scan(lo, hi))
        elif i < self.h + self.w:
            lo, _ = self.dirty(i)
            self.h = self.scan(lo, self.n)


class Pair(Single):
    """Remember the next hit only when it can be learned within the edit."""

    def setup(self):
        super().setup()
        self.b = -1

    def forget(self):
        if self.b != -1:
            self.drops += 1
            self.b = -1

    def update(self, i):
        if self.bypass:
            self.h = self.scan(0, self.n)
            return
        if i >= self.h + self.w:
            if i < self.b or self.b == self.n:
                # The edit is in the certified gap. Check just the changed
                # starts so a harmless write cannot erase a distant fallback.
                lo, hi = self.dirty(i)
                new = self.scan(lo, hi)
                if new < self.b:
                    self.b = new
                    self.saves += 1
            elif i < self.b + self.w:
                self.forget()
            return
        lo, hi = self.dirty(i)
        before = hi <= self.h
        if before:
            tail = self.h
        elif hi <= self.b:
            tail = self.b
        else:
            self.forget()
            self.h = self.scan(lo, self.n)
            return

        first = self.scan(lo, hi)
        if first < self.n:
            # Keep overlapping hits. A second scan never revisits a start.
            other = self.scan(first + 1, hi) if first + 1 < hi else self.n
            self.h, self.b = first, min(other, tail)
            self.saves += 1
        elif not before:
            self.h = tail
            self.promotions += 1
            self.forget()


def low_bit(x):
    return (x & -x).bit_length() - 1


class Index(Search):
    """One bit per candidate and one summary bit per 64 candidates. N <= 4096."""

    def select(self):
        self.selects += 1
        if self.top:
            k = low_bit(self.top)
            self.h = 64 * k + low_bit(self.words[k])
        else:
            self.h = self.n

    def setup(self):
        self.words = [0] * ((self.n + 63) // 64)
        self.top = 0
        for j in range(self.n):
            if self.test(j):
                self.words[j >> 6] |= 1 << (j & 63)
                self.changes += 1
        for k, word in enumerate(self.words):
            if word:
                self.top |= 1 << k
                self.summaries += 1
        self.select()

    def update(self, i):
        lo, hi = self.dirty(i)
        changed = False
        for j in range(lo, hi):
            k, bit = j >> 6, 1 << (j & 63)
            word = self.words[k]
            new = word | bit if self.test(j) else word & ~bit
            if new != word:
                self.words[k] = new
                self.changes += 1
                changed = True
                if not word:
                    self.top |= 1 << k
                    self.summaries += 1
                elif not new:
                    self.top &= ~(1 << k)
                    self.summaries += 1
        if changed:
            self.select()


def over(a, j):
    return a[j] + a[j + 1] + a[j + 2] > 14


def plans(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    n = 2048
    centers = [range(80, 440, 9), range(660, 1010, 9), range(1770, 2030, 9)]
    far = centers[2][pick(len(centers[2]))]
    base = [pick(4) for _ in range(n + 2)]
    for band in centers:
        for i in band:
            base[i - 2:i + 3] = [0, 6, 0, 6, 0]
    base[far] = 4
    short, nested, noise, parked = [], [], [], [(centers[0][0], 4)]
    for _ in range(64):
        x, y = (band[pick(len(band))] for band in centers[:2])
        up = 3 + pick(3)
        short.extend(((x, up), (x, 0)))
        nested.extend(((y, 4), (x, up), (x, 0), (y, 0)))
        noise.extend(((x, up), (y, 1), (x, 0), (y, 0)))
        parked.extend(((y, 1), (y, 0)))
    yield "brief", base, short
    yield "stack", base, nested
    yield "noise", base, noise
    yield "parked", base, parked

    # Initial candidates and edits need not be isolated.
    varied = [pick(6) for _ in range(n + 2)]
    edits = [(pick(n + 2), pick(8)) for _ in range(256)]
    yield "mixed", varied, edits
    early = base.copy()
    early[:3] = [6, 5, 6]
    yield "gate", early, [(1, 0)] + short


def oracle(data, writes):
    a = list(data)
    replies = []
    for step in range(len(writes) + 1):
        if step:
            i, value = writes[step - 1]
            a[i] = value
        replies.append(next((j for j in range(len(a) - 2)
                             if sum(a[j:j + 3]) > 14), -1))
    return a, tuple(replies)


def run(seed, name, data, writes):
    expected_data, expected = oracle(data, writes)
    engines = [kind(data, 3, over) for kind in (Search, Single, Pair, Index)]
    outputs = []
    initial = []
    for e in engines:
        e.setup()
        initial.append((e.tests, e.changes, e.summaries))
        outputs.append([e.reply()])
    for step, (i, value) in enumerate(writes, 1):
        for e, out in zip(engines, outputs):
            e.a[i] = value
            e.update(i)
            out.append(e.reply())
            assert out[-1] == expected[step], (seed, name, step, type(e).__name__)
    for e, out, setup in zip(engines, outputs, initial):
        tests, words, summary = setup
        assert e.a == expected_data and tuple(out) == expected
        print(seed, name, type(e).__name__, len(writes), tests, e.tests - tests,
              e.scans, e.bounds, e.saves, e.drops, e.promotions,
              words, summary, e.changes - words, e.summaries - summary, e.selects)
    return outputs, expected


def exhaustive():
    # All binary strings, all patterns, all pairs of writes at length four.
    # Force repair to check witness transitions on short data.
    count = 0
    for w in (2, 3):
        for pattern in product(range(2), repeat=w):
            def match(a, j):
                return tuple(a[j:j + w]) == pattern

            def found(a):
                return [j for j in range(5 - w) if match(a, j)]

            for state in product(range(2), repeat=4):
                for i, j in product(range(4), repeat=2):
                    e = Pair(state, w, match)
                    e.setup()
                    e.bypass = False
                    for pos in (i, j, j, i):
                        e.a[pos] ^= 1
                        e.update(pos)
                        hits = found(e.a) + [e.n, e.n]
                        assert e.h == hits[0] and e.b in (-1, hits[1])
                        count += 1
    return count


if __name__ == "__main__":
    print("seed plan engine edits setupTests editTests scans bounds saves drops promotions",
          "setupWords setupSummary editWords editSummary selects")
    saved = [run(seed, name, data, writes)
             for seed in (23, 71) for name, data, writes in plans(seed)]
    print("small checks", exhaustive())
    for outputs, expected in saved:
        assert all(tuple(out) == expected for out in outputs)
