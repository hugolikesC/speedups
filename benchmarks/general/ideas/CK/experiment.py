"""Automatically watch a decisive row of a pure any/all query."""

from dataclasses import dataclass


_LIMIT = 64
_COOLDOWN = 8
_BULK = 8


def direct(cells, n, predicate, quantifier=any):
    return quantifier(predicate(cells, i) for i in range(n))


@dataclass
class Work:
    calls: int = 0
    reads: int = 0
    skipped: int = 0
    hits: int = 0
    probes: int = 0
    logs: int = 0
    traced: int = 0
    adds: int = 0
    distinct: int = 0
    installs: int = 0
    released: int = 0
    peak: int = 0


class _Log:
    def __init__(self, cells):
        self.cells = cells
        self.keys = set()
        self.reads = 0

    def __getitem__(self, key):
        self.reads += 1
        if self.reads <= _LIMIT:
            self.keys.add(key)
        return self.cells[key]


class Decision:
    """Use watch=False for the previous-witness-first baseline."""

    def __init__(self, cells, n, predicate, quantifier=any, *, watch=True):
        if quantifier is not any and quantifier is not all:
            raise ValueError("only any and all are supported")
        self._cells = list(cells)
        self._rows = range(n)
        self._test = predicate
        self._decisive = quantifier is any
        self._watch = watch
        self._hint = None
        self._proof = None
        self._used = False
        self._pause = 0
        self._seen = False
        self.work = Work()

    def _retry(self, bulk):
        # Learn on an evaluation the hint baseline would already perform.
        if not self._watch or bulk or self._pause:
            if self._pause:
                self._pause -= 1
            return self._test(self._cells, self._hint) == self._decisive

        log = _Log(self._cells)
        valid = self._test(log, self._hint) == self._decisive
        w = self.work
        size = len(log.keys)
        w.logs += 1
        w.traced += log.reads
        w.adds += min(log.reads, _LIMIT)
        w.distinct += size
        w.peak = max(w.peak, size)
        if valid and 4 <= log.reads <= _LIMIT:
            self._proof = log.keys
            self._used = False
            w.installs += 1
        else:
            w.released += size
            self._pause = _COOLDOWN
        return valid

    def apply(self, edits):
        """Apply a list or tuple of (index, value) writes, then return a bool."""
        if not edits and self._seen:
            return self._decisive if self._hint is not None else not self._decisive
        self._seen = True
        bulk = len(edits) > _BULK
        for key, value in edits:
            self._cells[key] = value
            if self._proof is not None:
                if not bulk:
                    self.work.probes += 1
                    if key not in self._proof:
                        continue
                self.work.released += len(self._proof)
                self._proof = None
                if not self._used:
                    self._pause = _COOLDOWN

        if self._proof is not None:
            self._used = True
            self.work.hits += 1
            return self._decisive

        old = self._hint
        if old is not None and self._retry(bulk):
            return self._decisive
        for i in self._rows:
            if i == old:
                self.work.skipped += 1
            elif self._test(self._cells, i) == self._decisive:
                self._hint = i
                return self._decisive
        self._hint = None
        return not self._decisive


# The following instrumentation and synthetic streams are only for the demo.
class _Meter:
    def __init__(self, cells, work):
        self.cells, self.work = cells, work

    def __getitem__(self, key):
        self.work.reads += 1
        return self.cells[key]


def replay(mode, cells, n, test, quantifier, batches):
    def measured(view, row):
        w.calls += 1
        return test(_Meter(view, w), row)

    if mode == "direct":
        w = Work()
        data = list(cells)
        answers = []
        for edits in batches:
            for key, value in edits:
                data[key] = value
            answers.append(direct(data, n, measured, quantifier))
    else:
        assert mode in ("hint", "watch")
        query = Decision(cells, n, measured, quantifier, watch=mode == "watch")
        w = query.work
        answers = [query.apply(edits) for edits in batches]
        assert w.distinct - w.released == len(query._proof or ())
    return answers, w


def examples():
    # Fixed-length document with two candidate occurrences of a phrase.
    word = tuple(map(ord, "quarterly report"))
    text = [32] * 320
    text[256:272] = word
    text[288:304] = word
    text[288] = 32

    def matches(a, i):
        return all(a[i + j] == ch for j, ch in enumerate(word))

    edits = [[(t * 71 % 220, 97 + t % 8)] for t in range(192)]
    edits[64].append((256, 32))
    edits[68].append((288, word[0]))
    edits[132].extend(((288, 32), (256, word[0])))
    yield "phrase", text, len(text) - len(word) + 1, matches, any, edits

    # Parent links in a catalog. Every entry must reach root within 11 steps.
    links = [0] * 193
    for start, end in ((161, 170), (181, 192)):
        for i in range(start + 1, end + 1):
            links[i] = i - 1

    def shallow(a, i):
        node = i + 1
        for _ in range(11):
            node = a[node]
            if node == 0:
                return True
        return False

    edits = [[(4 + t % 157, t % 4)] for t in range(192)]
    for t, key, value in ((32, 191, 0), (39, 191, 190), (80, 191, 170),
                          (88, 190, 0), (132, 170, 0), (136, 170, 169)):
        edits[t].append((key, value))
    yield "catalog", links, 192, shallow, all, edits

    # Bright 4-by-4 regions in a grayscale image with sparse pixel edits.
    pixels = [0] * 400
    offsets = tuple(y * 20 + x for y in range(4) for x in range(4))
    for offset in offsets:
        pixels[336 + offset] = 200

    def bright(a, i):
        start = (i // 17) * 20 + i % 17
        return sum(a[start + j] for j in offsets) >= 16 * 180

    edits = [[(t * 31 % 320, t % 80), (t * 17 % 320, 79 - t % 80)]
             for t in range(192)]
    for t in range(15, 192, 16):
        edits[t].append((399, 180 + t % 21))
    for t, value in ((45, 0), (47, 200)):
        edits[t].extend((336 + j, value) for j in range(4))
    yield "image", pixels, 289, bright, any, edits

    # Order fulfillment. A qualifying warehouse tends to be near the front.
    need = tuple(1 + j % 6 for j in range(24))
    stocks = [8] * (12 * 24)
    for i in range(1, 12):
        stocks[i * 24] = 0

    def fills(a, i):
        return all(a[i * 24 + j] >= qty for j, qty in enumerate(need))

    edits = [[((t * 7 % 12) * 24 + 1 + t * 5 % 23, 6 + t % 8)]
             for t in range(192)]
    edits[96].extend(((0, 0), (24, 8)))
    edits[143].append((24, 0))
    edits[145].append((0, 8))
    yield "order", stocks, 12, fills, any, edits

    # Adverse workloads: no witness, moving winner, hot key, too many reads.
    def positive(a, i):
        return a[i] > 0

    yield "absent", [0] * 64, 64, positive, any, [
        [(t % 64, -t - 1)] for t in range(192)]
    yield "moving", [0, 0], 2, positive, any, [
        [(t % 2, 1), (1 - t % 2, 0)] for t in range(192)]
    yield "hot", [1] * 16, 1, lambda a, i: sum(a[j] for j in range(16)) > 0, any, [
        [(0, t % 2)] for t in range(192)]
    yield "wide", [1] * 129, 1, lambda a, i: all(a[j] == 1 for j in range(128)), any, [
        [(128, t % 2)] for t in range(192)]


def main():
    print("case mode cells rows batches writes true", *Work.__annotations__, "live")
    for name, *args in examples():
        cells, n, _, _, batches = args
        reference = None
        for mode in ("direct", "hint", "watch"):
            answers, w = replay(mode, *args)
            if reference is None:
                reference = answers
            assert answers == reference
            assert all(type(x) is bool for x in answers)
            print(name, mode, len(cells), n, len(batches), sum(map(len, batches)),
                  sum(answers), *vars(w).values(), w.distinct - w.released)


if __name__ == "__main__":
    main()
