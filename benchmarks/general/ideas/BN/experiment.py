"""Ordered block scans with reuse from the immediately preceding job."""

from dataclasses import dataclass


@dataclass
class Work:
    calls: int = 0
    visits: int = 0
    anchors: int = 0
    probes: int = 0
    states: int = 0
    hits: int = 0
    rows: int = 0
    marks: int = 0
    roots: int = 0

    def compute(self, step, option, state, page):
        self.calls += 1
        self.visits += len(page)
        return step(option, state, page)


class Direct:
    def __init__(self):
        self.work = Work()

    def run(self, step, option, start, pages):
        rows = []
        state = start
        for page in pages:
            state, row = self.work.compute(step, option, state, page)
            rows.append(row)
        self.work.rows += len(rows)
        return state, tuple(rows)


@dataclass(slots=True)
class _Job:
    step: object
    option: int
    pages: tuple
    marks: list
    reply: tuple


def _matches(work, old, j, page, state):
    work.probes += 1
    if 0 <= j < len(old.pages) and old.pages[j] is page:
        work.states += 1
        return old.marks[j] == state
    return False


class Reuse:
    """Keep one job. Match a page by distance from either end, then state."""

    def __init__(self):
        self.work = Work()
        self._last = None

    def run(self, step, option, start, pages):
        old = self._last
        work = self.work
        enabled = False
        shift = preferred = 0
        if old is not None and step is old.step and option == old.option:
            if pages is old.pages and start == old.marks[0]:
                work.roots += 1
                return old.reply
            if pages and old.pages:
                shift = len(old.pages) - len(pages)
                work.anchors += 1
                if pages[0] is old.pages[0]:
                    enabled = True
                else:
                    work.anchors += 1
                    enabled = pages[-1] is old.pages[-1]
                    preferred = shift

        rows = []
        marks = [start]
        state = start
        for i, page in enumerate(pages):
            hit = False
            if enabled:
                j = i + preferred
                hit = _matches(work, old, j, page, state)
                if not hit and shift:
                    j = i + shift - preferred
                    hit = _matches(work, old, j, page, state)
                    if hit:
                        preferred = shift - preferred
            if hit:
                work.hits += 1
                state, row = old.marks[j + 1], old.reply[1][j]
            else:
                state, row = work.compute(step, option, state, page)
            rows.append(row)
            marks.append(state)

        work.rows += len(rows)
        work.marks += len(marks)
        reply = state, tuple(rows)
        self._last = _Job(step, option, pages, marks, reply)
        return reply


# Each example consumes one byte and emits one byte per record.
def quotes(quote, inside, page):
    """Classify text before each character in a simple quoted-field dialect."""
    out = bytearray()
    for x in page:
        out.append(inside)
        if x == quote:
            inside = 1 - inside
    return inside, bytes(out)


def changes(limit, previous, page):
    """Flag sample jumps relative to the previous reading, across pages."""
    out = bytearray()
    for x in page:
        out.append(abs(x - previous) > limit)
        previous = x
    return previous, bytes(out)


def rewards(every, credit, page):
    """Charge zero for each k-th item. A zero-price separator ends a basket."""
    out = bytearray()
    for price in page:
        credit = (credit + 1) % every if price else 0
        out.append(price if credit else 0)
    return credit, bytes(out)


def edits(pages, new):
    a = (new,) + pages
    b = a[:11] + (a[20], a[20]) + a[11:]
    c = b[:5] + b[9:]
    d = c[:2] + (c[7],) + c[3:7] + (c[2],) + c[8:]
    e = d[:12] + (new,) + d[13:]
    return pages, a, b, c, d, e, e


def fixtures():
    # Each sequence has 32 base pages plus one inserted page.
    text = tuple((b'"' if i % 7 in (1, 2) else b' ') +
                 (b'notes on field ' * 9)[:126] + bytes((65 + i,))
                 for i in range(33))
    samples = tuple(bytes((11*i + 3*j) % 197 for j in range(128))
                    for i in range(33))
    prices = tuple(bytes(1 + (17*i + 7*j) % 120 for j in range(127))
                   + bytes((0 if i % 4 == 3 else 30 + i,))
                   for i in range(33))
    for step, opt, data in ((quotes, 34, text), (changes, 15, samples),
                            (rewards, 5, prices)):
        yield step.__name__, [(step, opt, 0, p)
                              for p in edits(data[:-1], data[-1])]

    # Change one quote. All following entry states flip.
    pages = text[:-1]
    odd = (b'"' + pages[0][1:],) + pages[1:]
    yield "diverge", [(quotes, 34, 0, p) for p in (pages, odd, pages)]
    pages = samples[:-1]
    yield "options", [(changes, opt, 0, pages) for opt in (3, 19, 3)]
    copies = tuple(memoryview(p).tobytes() for p in pages)
    yield "rebuilt", [(changes, 15, 0, p) for p in (pages, copies, pages)]
    # Both outer pages stay fixed. A rotation defeats the interior guesses.
    rotate = pages[:1] + pages[2:-1] + pages[1:2] + pages[-1:]
    yield "rotate", [(changes, 15, 0, p) for p in (pages, rotate, pages)]


def compare(jobs):
    direct, reuse = Direct(), Reuse()
    saved = []
    for job in jobs:
        expected = direct.run(*job)
        answer = reuse.run(*job)
        if answer != expected:
            raise AssertionError("different ordered replies")
        saved.append((answer, expected))
    counts = direct.work, reuse.work
    del direct, reuse
    if any(a != b for a, b in saved):
        raise AssertionError("previous reply changed")
    return counts


def main():
    print("case jobs direct_calls direct_visits calls visits anchors probes "
          "state_tests hits rows marks roots")
    for label, jobs in fixtures():
        for name, group in ((label + "/cold", jobs[:1]), (label, jobs)):
            a, b = compare(group)
            print(name, len(group), a.calls, a.visits, b.calls, b.visits,
                  b.anchors, b.probes, b.states, b.hits, b.rows, b.marks, b.roots)


if __name__ == "__main__":
    main()
