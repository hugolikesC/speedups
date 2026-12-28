"""Transfer test: classify packed text pages in input order, without timing."""

from random import Random


B = 512
Q = 8
MODES = ("direct", "prior", "fixed", "capped", "scan", "earn", "renew")


def category(x):
    if x in b" \t\r\n":
        return 0
    if 48 <= x <= 57:
        return 1
    if 65 <= x <= 90 or 97 <= x <= 122 or x == 95:
        return 2
    if 33 <= x <= 126:
        return 3
    return 4


class Cache:
    """Exact memoization for pure, fixed-width bytes -> bytes transforms."""

    def __init__(self, transform, mode, size):
        self.transform = transform
        self.learn = mode in ("scan", "earn", "renew")
        self.earn = mode in ("earn", "renew")
        self.retry = mode == "renew"
        self.credit = 2
        self.refills = self.renewals = 0
        self.limit = mode != "fixed"
        self.slots = range(1 if mode == "prior" else 2)
        self.keys = [None] * len(self.slots)
        self.values = [None] * len(self.slots)
        self.tests = (0,) if self.learn else (0, size // 2, size - 2)
        if mode == "prior":
            self.tests = (size - 1,)
        self.debt = self.decays = self.skips = 0
        self.visits = self.guards = self.searched = self.changes = 0
        self.failed = self.equal = self.identity = self.stores = 0

    def _reject(self, old, page):
        for offset in self.tests:
            self.guards += 1
            if old[offset] != page[offset]:
                return True
        return False

    def _locate(self, old, page):
        # Only run after failed full equality. Charge the scan separately.
        for j in range(len(page)):
            if old[j] != page[j]:
                self.tests = (j,)
                self.changes += 1
                self.searched += j + 1
                if self.earn:
                    self.credit = 0
                return

    def __call__(self, page):
        if self.debt:
            self.debt -= 1
            self.decays += 1

        for slot in self.slots:
            old = self.keys[slot]
            if old is None:
                break
            self.visits += 1
            if old is page:
                self.identity += 1
            elif self.debt > Q:
                self.skips += 1
                continue
            elif self._reject(old, page):
                continue
            elif page == old:
                self.equal += 1
            else:
                self.failed += 1
                if self.limit:
                    self.debt += Q
                # Give a stale offset another chance even after zero hits.
                if self.retry and self.failed % 4 == 0 and self.credit < 2:
                    self.renewals += 1
                    self.refills += 2 - self.credit
                    self.credit = 2
                if self.learn and slot == 0 and self.credit == 2:
                    self._locate(old, page)
                continue

            if self.earn and self.credit < 2:
                self.credit += 1
                self.refills += 1
            answer = self.values[slot]
            if slot == 0:
                if page is not old:
                    self.keys[0] = page
                    self.stores += 1
                return answer
            return self._promote(page, answer)

        return self._promote(page, self.transform(page))

    def _promote(self, page, answer):
        if len(self.slots) == 2:
            self.keys[1] = self.keys[0]
            self.values[1] = self.values[0]
            self.stores += 2
        self.keys[0] = page
        self.values[0] = answer
        self.stores += 2
        return answer


def experiment(mode, pages, expected):
    if mode == "prior":
        rows = tuple(bytes((category(i),)) for i in range(256))
        lookup = rows.__getitem__

        def transform(page):
            return b"".join(map(lookup, page))
    else:
        table = bytes(map(category, range(256)))

        def transform(page):
            return page.translate(table)

    builds = 0

    def counted(page):
        nonlocal builds
        builds += 1
        return transform(page)

    run = counted if mode == "direct" else Cache(counted, mode, B)
    saved = []
    for i, page in enumerate(pages):
        result = run(page)
        assert type(result) is bytes and result == expected[i]
        saved.append(result)

    if mode == "direct":
        counters = (0,) * 13
    else:
        assert builds + run.equal + run.identity == len(pages)
        if run.limit:
            assert run.failed <= 2 + (len(pages) - 1) // Q
            assert 0 <= run.debt == Q * run.failed - run.decays <= 2 * Q
        if run.earn:
            assert run.renewals <= run.failed // 4
            assert run.changes <= 1 + (run.equal + run.identity) // 2 + run.renewals
            assert run.credit == 2 + run.refills - 2 * run.changes
        counters = (run.equal, run.identity, run.failed, run.guards,
                    run.searched, run.changes, run.visits, run.stores,
                    run.skips, run.decays, run.debt, run.refills, run.renewals)
    del run
    assert saved == expected
    equal, _, failed, guards, searched = counters[:5]
    ceiling = 3 * B * builds + 2 * B * (equal + failed) + 2 * (guards + searched)
    if mode in ("earn", "renew"):
        limit = failed + 1 + (failed // 4 if mode == "renew" else 0)
        assert ceiling <= (3 * B + 4) * len(pages) + 2 * B * limit
    return (builds, builds * B, *counters, ceiling)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def line():
        return bytes(32 + pick(95) for _ in range(B - 1)) + b"\n"

    def variants(offset):
        base = line()
        return [base[:offset] + token + base[offset + 1:]
                for token in (b" ", b"7", b"z")]

    def mix(bank, count):
        return [bytes(bytearray(bank[pick(2)])) for _ in range(count)]

    bank = variants(B - 3 - pick(120))
    yield "mix", mix(bank, 128)
    other = variants(2 + pick(120))
    yield "switch", (mix(bank, 32) + [line() for _ in range(32)]
                     + mix(other, 32) + [line()] * 32)
    yield "cycle", [bytes(bytearray(bank[i % 3])) for i in range(128)]

    # Cumulative edits at late, distinct offsets defeat the last discriminator.
    moving = bytearray(line())
    walk = [bytes(moving)]
    offset = pick(128)
    for i in range(127):
        j = B - 3 - (offset + i) % 128
        moving[j] = 32 if moving[j] != 32 else 65
        walk.append(bytes(moving))
    yield "walk", walk
    # After the walk the cached offset is useless for a different pair.
    yield "trap", walk[:32] + [bytes(bytearray(other[i % 2])) for i in range(96)]


def main():
    assert bytes(map(category, b" 0_Az$\x80")) == bytes((0, 1, 2, 2, 2, 3, 4))
    totals = {}
    for seed in (17, 43):
        for name, pages in cases(seed):
            assert len(pages) == 128 and all(len(p) == B for p in pages)
            expected = [bytes(map(category, page)) for page in pages]
            for mode in MODES:
                counts = experiment(mode, pages, expected)
                key = name, mode
                prior = totals.get(key, (0,) * len(counts))
                totals[key] = tuple(x + y for x, y in zip(prior, counts))
    print("Both seeds combined, 256 calls per row")
    print("trace method builds bytes equal identity fail guardPairs scanPairs"
          " changes visits stores skips decays endDebtSum refills renewals ceiling")
    for (name, mode), counts in totals.items():
        print(name, mode, *counts)


if __name__ == "__main__":
    main()
