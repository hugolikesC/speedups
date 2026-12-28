"""Packed byte-to-record expansion with a bounded adjacent-page cache."""

from random import Random
from struct import pack


class Expand:
    """Direct expansion. Pass a recipe or a compiled table's __getitem__."""

    def __init__(self, row):
        self.row = row
        self.calls = self.items = self.written = 0

    def __call__(self, page):
        result = b"".join(map(self.row, page))
        self.calls += 1
        self.items += len(page)
        self.written += len(result)
        return result


class Replay:
    """For a pure transform of nonempty immutable bytes to immutable bytes."""

    def __init__(self, transform, period=8):
        if type(period) is not int or period < 1:
            raise ValueError("period must be positive")
        self.transform = transform
        self.period = period
        self.source = self.result = None
        self.debt = self.repayments = 0
        self.identical = self.skipped = self.rejected = 0
        self.matched = self.failed = 0

    def __call__(self, page):
        if self.debt:
            self.debt -= 1
            self.repayments += 1
        old = self.source
        if old is page:
            self.identical += 1
            return self.result
        if old is not None:
            if self.debt > self.period:
                self.skipped += 1
            elif old[-1] != page[-1]:
                self.rejected += 1
            elif page == old:
                self.matched += 1
                self.source = page
                return self.result
            else:
                # Reserve room for a second probe after a single transition.
                self.failed += 1
                self.debt += self.period
        result = self.transform(page)
        self.source = page
        self.result = result
        return result


def rgb(x):
    return bytes((x, 255 - x, x * x // 255))


def pcm(x):
    return pack("<h", (x - 128) * 256)


def decimal(x):
    return b"%d," % x


def streams():
    rng = Random(1)

    def noise(last):
        return bytes(int(rng.random() * 256) for _ in range(255)) + bytes((last,))

    def copies(page, count):
        return [bytes(bytearray(page)) for _ in range(count)]

    a, b, c = noise(200), noise(201), noise(202)

    def near(x):
        return b[:-2] + bytes((x, b[-1]))

    # The first near duplicate must differ from b, too.
    hard = [near((b[-2] + i + 1) % 256) for i in range(128)]
    unrelated = [noise(i) for i in range(128)]
    yield "switch", (copies(a, 24) + unrelated[:32] + [b] * 24
                     + hard[:25] + copies(c, 23))
    yield "unrelated", unrelated
    yield "late", hard
    # Changes at indices 1, 2, 9, 17, ... align with the period-8 probes.
    yield "blind", [near(i if i < 2 else 2 + (i - 1) // 8) for i in range(128)]


def trial(recipe, pages):
    table = tuple(map(recipe, range(256)))
    direct = Expand(recipe)
    compiled = Expand(table.__getitem__)
    always = Expand(table.__getitem__)
    bounded = Replay(Expand(table.__getitem__))
    prior = cached = None
    probes = 0
    saved = []
    for page in pages:
        expected = direct(page)
        plain = compiled(page)
        if prior is not page:
            if prior is not None:
                probes += 1
            if prior != page:
                cached = always(page)
            prior = page
        answer = bounded(page)
        assert type(answer) is bytes and expected == plain == cached == answer
        saved.append((answer, expected))

    work = bounded.transform
    hits = bounded.identical + bounded.matched
    assert work.calls + hits == direct.calls
    assert work.calls == 1 + bounded.skipped + bounded.rejected + bounded.failed
    assert compiled.written == direct.written
    assert 0 <= bounded.debt <= 2 * bounded.period
    assert bounded.debt == bounded.period * bounded.failed - bounded.repayments
    guards = bounded.rejected + bounded.matched + bounded.failed
    assert all(len(page) == len(pages[0]) for page in pages)
    span = 2 * len(pages[0]) * (bounded.matched + bounded.failed)
    saved_io = direct.items - work.items + 2 * (direct.written - work.written)
    margin = saved_io - 2 * guards - span
    summary = (
        sum(map(len, table)), direct.items, direct.written,
        always.calls, always.written, probes, work.calls, work.items, work.written,
        bounded.identical, bounded.matched, bounded.failed, bounded.rejected,
        bounded.skipped, bounded.repayments, margin,
    )
    del bounded
    assert all(got == want for got, want in saved)
    return summary


def check_bound():
    # Exercise all intervals, including those that start in debt.
    for period in (1, 2, 3, 8):
        for _, pages in streams():
            replay = Replay(lambda page: page, period)
            failures = [0]
            for page in pages:
                assert replay(page) == page
                assert 0 <= replay.debt <= 2 * period
                failures.append(replay.failed)
            for end in range(1, len(failures)):
                for start in range(end):
                    assert failures[end] - failures[start] <= 2 + (end - start - 1) // period


def main():
    assert rgb(255) == b"\xff\x00\xff"
    assert pcm(0) == b"\x00\x80"
    assert decimal(19) == b"19,"
    a, b, c = b"Ax", b"Bx", b"Cx"
    replay = Replay(Expand(decimal))
    for page in (a, b, c, c):
        assert replay(page) == b"".join(map(decimal, page))
    assert replay.failed == 2 and replay.identical == 1 and replay.debt > replay.period
    check_bound()
    print("recipe case setup_B direct_items direct_B always_calls always_B probes"
          " bounded_calls bounded_items bounded_B identity equal fail veto skip"
          " repayments margin_B")
    for name, pages in streams():
        for recipe in (rgb, pcm, decimal):
            print(recipe.__name__, name, *trial(recipe, pages))


if __name__ == "__main__":
    main()
