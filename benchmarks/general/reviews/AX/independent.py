"""Byte offset to one-based source line. Run python3 -B independent.py."""

from random import Random


class Direct:
    def __init__(self, text):
        self.text = text
        self.source = self.read = self.write = self.meta = 0
        self.masks = self.pops = 0

    def line(self, p):
        self.source += p
        return 1 + self.text.count(b"\n", 0, p)

    def apply(self, offsets):
        return tuple(self.line(p) for p in offsets)

    def report(self):
        payload = self.source + self.read + self.write
        return (payload + self.meta, payload, self.source, self.read, self.write,
                self.meta, self.masks, self.pops)


class Growing(Direct):
    """Keep exactly one line number per offset through the high-water mark."""
    def __init__(self, text):
        super().__init__(text)
        self.lines = [1]
        self.write = 1

    def line(self, p):
        if not p:
            return 1
        self.meta += 1
        h = len(self.lines) - 1
        self.read += 1
        if p <= h:
            return self.lines[p]
        value = self.lines[h]
        for i in range(h, p):
            value += self.text[i] == 10
            self.lines.append(value)
        self.source += p - h
        self.write += p - h
        return value


class Whole(Direct):
    """Original shared purchase rule. Price includes the offset-zero sentinel."""
    def __init__(self, text):
        super().__init__(text)
        self.left = 2 * len(text) + 1
        self.meta = 2

    def line(self, p):
        if p <= 1:
            return super().line(p)
        self.meta += 1
        if self.left:
            self.meta += 1
            if p - 1 < self.left:
                self.left -= p - 1
                return super().line(p)
            self.left = 0
            value = 1
            self.lines = [value]
            self.write = 1
            for byte in self.text:
                value += byte == 10
                self.lines.append(value)
                self.source += 1
                self.write += 1
        self.read += 1
        return self.lines[p]


class Cursor(Direct):
    """Count from the previous query or the start, whichever is closer."""
    def __init__(self, text):
        super().__init__(text)
        self.pos, self.value = 0, 1
        self.meta = 2

    def line(self, p):
        if not p:
            return 1
        self.meta += 2
        h, value = self.pos, self.value
        if p == h:
            return value
        if p <= h - p:
            value = super().line(p)
        elif p < h:
            self.source += h - p
            value -= self.text.count(b"\n", p, h)
        else:
            self.source += p - h
            value += self.text.count(b"\n", h, p)
        self.meta += 2
        self.pos, self.value = p, value
        return value


class Breaks(Direct):
    """Only keep the offsets immediately after LF bytes, in increasing order."""
    def __init__(self, text):
        super().__init__(text)
        self.ends = []
        self.high = 0
        self.meta = 1

    def line(self, p):
        if not p:
            return 1
        self.meta += 2
        h, hi = self.high, len(self.ends)
        if p >= h:
            for i in range(h, p):
                if self.text[i] == 10:
                    self.ends.append(i + 1)
                    hi += 1
                    self.write += 1
            if p > h:
                self.meta += 1
                self.high = p
                self.source += p - h
            return hi + 1
        lo = 0
        while lo < hi:
            mid = (lo + hi) // 2
            self.read += 1
            if self.ends[mid] <= p:
                lo = mid + 1
            else:
                hi = mid
        return lo + 1


class Blocks(Direct):
    """Grow on demand. Each block is a base line plus a 64-bit delimiter mask."""
    delay = False

    def __init__(self, text):
        super().__init__(text)
        self.base = []
        self.bits = []
        self.next_line = 1
        self.meta = 1
        if self.delay:
            self.paid = 0
            self.meta += 1

    def line(self, p):
        if p <= 2:
            return super().line(p)
        block, last = divmod(p - 1, 64)
        self.meta += 1
        start = len(self.bits)
        if block < start:
            base, mask = self.base[block], self.bits[block]
            self.read += 2
        else:
            self.meta += 2
            value, n = self.next_line, len(self.text)
            for j in range(start, block + 1):
                first = j * 64
                end = min(first + 64, n)
                if self.delay and j == block:
                    # Only the last partial block can avoid a full scan.
                    # Earlier queries' charges expire when we cross a block.
                    if start == j:
                        self.meta += 1
                        paid = self.paid
                    else:
                        self.next_line = value
                        self.meta += 1
                        paid = 0
                    paid += max(0, p - first - 2)
                    self.meta += 1
                    if paid < end - first + 2:
                        self.paid = paid
                        self.source += p - first
                        return value + self.text.count(b"\n", first, p)
                    self.paid = 0
                base, mask = value, 0
                for i in range(first, end):
                    if self.text[i] == 10:
                        mask |= 1 << (i - first)
                        self.masks += 1
                self.base.append(base)
                self.bits.append(mask)
                self.source += end - first
                self.write += 2
                value += mask.bit_count()
                self.pops += 1
            self.next_line = value
            self.meta += 1
        self.pops += 1
        return base + (mask & ((1 << (last + 1)) - 1)).bit_count()


class Deferred(Blocks):
    """Spend only in the current unfinished block, sharing one counter."""
    delay = True


METHODS = (Direct, Whole, Growing, Cursor, Breaks, Blocks, Deferred)


def replay(text, requests):
    # Separate oracle. Valid byte offsets count LF bytes strictly before p.
    lines = [1]
    for b in text:
        lines.append(lines[-1] + (b == 10))
    saved = []
    plans = [method(text) for method in METHODS]
    clients = [plans] * 16
    high = positive = 0
    for turn, group in enumerate(requests):
        expected = tuple(lines[p] for p in group)
        for plan in clients[turn % 16]:
            result = plan.apply(group)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == expected
            saved.append((result, expected))
        high = max(high, max(group, default=0))
        positive += sum(p > 0 for p in group)
        excess = plans[0].source - positive
        price = 2 * len(text) + 1
        assert plans[1].report()[1] <= positive + 2 * min(price, excess)
        assert plans[2].report()[0] == 2 * high + 1 + 2 * positive
    rows = [plan.report() for plan in plans]
    del plan, plans, clients
    assert all(x == y for x, y in saved)
    return rows


def trials(seed):
    random = Random(seed).random

    def draw(n):
        return int(n * random())

    def batches(offsets):
        # Sixteen clients share this snapshot, one variable batch per turn.
        pos, groups = 0, []
        while pos < len(offsets):
            size = 1 + draw(31)
            groups.append(tuple(offsets[pos:pos + size]))
            pos += size
        return groups

    text = bytes(10 if draw(29) == 0 else 97 + draw(26) for _ in range(8192))
    scattered = [draw(len(text) + 1) for _ in range(1024)]
    yield "scattered", text, batches(scattered)
    yield "forward", text, batches(sorted(scattered))
    yield "dense", text, batches([draw(len(text) + 1) for _ in range(8192)])
    yield "single", text, [(3,)]
    for m in (32, 64):
        visits = []
        for _ in range(5):
            group = list(range(1, m + 1))
            for i in range(m - 1, 0, -1):
                j = draw(i + 1)
                group[i], group[j] = group[j], group[i]
            visits.extend(group)
        yield "window" + str(m), text[:m * m], batches(visits)


def main():
    for n in (0, 1, 2, 63, 64, 65, 127, 128, 129):
        for text in (b"\n" * n, b"x" * n, (b"x\r\n" * (n + 1))[:n]):
            offsets = tuple(range(n + 1))
            replay(text, [(), offsets, offsets[::-1], (n, 0, n), ()])
    print("seed case batches offsets method total payload source reads writes meta masks popcounts")
    for seed in (1747, 9623):
        for name, text, groups in trials(seed):
            rows = replay(text, groups)
            q = sum(map(len, groups))
            for method, row in zip(METHODS, rows):
                print(seed, name, len(groups), q, method.__name__, *row)


if __name__ == "__main__":
    main()
