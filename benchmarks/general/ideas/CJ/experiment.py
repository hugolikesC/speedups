"""Exact reuse of an immutable, ordered map across successive snapshots."""

from dataclasses import dataclass
from typing import NamedTuple

WIDTH = 32


class Program(NamedTuple):
    transform: object
    options: object


class _Page(NamedTuple):
    rows: tuple
    stamp: object
    parent: object
    mask: int


@dataclass
class Build:
    loads: int = 0
    writes: int = 0
    table_slots: int = 0
    row_copies: int = 0
    tags: int = 0


@dataclass
class Work:
    jobs: int = 0
    cold: int = 0
    repeats: int = 0
    pages: int = 0
    parents: int = 0
    scans: int = 0
    probes: int = 0
    repaired: int = 0
    patched: int = 0
    rebuilt: int = 0
    calls: int = 0
    copies: int = 0


def load(rows, cost):
    """Partition an immutable tuple. Only load and revise mint pages."""
    count = (len(rows) + WIDTH - 1) // WIDTH
    cost.loads += 1
    cost.tags += count
    cost.table_slots += count
    cost.row_copies += len(rows)
    return tuple(_Page(rows[i:i + WIDTH], object(), None, 0)
                 for i in range(0, len(rows), WIDTH))


def revise(source, writes, cost):
    """Apply valid point writes in order. A restored reference clears its bit."""
    if not writes:
        return source
    pages = list(source)
    masks = [0] * len(source)
    cost.table_slots += 2 * len(source)
    for index, row in writes:
        p, j = divmod(index, WIDTH)
        old = source[p]
        if pages[p] is old:
            pages[p] = list(old.rows)
            cost.row_copies += len(old.rows)
        pages[p][j] = row
        cost.writes += 1
        if row is old.rows[j]:
            masks[p] &= ~(1 << j)
        else:
            masks[p] |= 1 << j

    changed = False
    for p, mask in enumerate(masks):
        if mask:
            old = source[p]
            pages[p] = _Page(tuple(pages[p]), object(), old.stamp, mask)
            cost.tags += 1
            cost.row_copies += len(old.rows)
            changed = True
        else:
            pages[p] = source[p]
    if not changed:
        return source
    cost.table_slots += len(source)
    return tuple(pages)


def _full(program, p, page, cost):
    fn, options = program
    cost.rebuilt += 1
    cost.calls += len(page.rows)
    start = p * WIDTH
    return tuple(fn(start + j, row, options) for j, row in enumerate(page.rows))


def direct(program, source, cost):
    cost.jobs += 1
    return tuple(_full(program, p, page, cost) for p, page in enumerate(source))


def _discover(old, new, cost):
    cost.parents += 1
    if new.parent is old.stamp:
        return new.mask
    # Skipped revision, branch, undo or fresh load. Stop as soon as the
    # page must be rebuilt, even if every remaining reference matches.
    cost.scans += 1
    limit = len(new.rows) // 2
    mask = 0
    for j, row in enumerate(new.rows):
        cost.probes += 1
        if row is not old.rows[j]:
            mask |= 1 << j
            if mask.bit_count() > limit:
                break
    return mask


def _update(program, p, old, new, answer, cost):
    cost.pages += 1
    if old is new:
        return answer
    mask = _discover(old, new, cost)
    if not mask:
        return answer
    if mask.bit_count() > len(new.rows) // 2:
        return _full(program, p, new, cost)

    cost.repaired += 1
    cost.copies += 2 * len(answer)
    rows = list(answer)
    fn, options = program
    start = p * WIDTH
    while mask:
        bit = mask & -mask
        j = bit.bit_length() - 1
        mask ^= bit
        rows[j] = fn(start + j, new.rows[j], options)
        cost.patched += 1
        cost.calls += 1
    return tuple(rows)


class Reuse:
    """A single previous job, with immutable inputs, options and output."""

    def __init__(self):
        self.previous = None
        self.cost = Work()

    def apply(self, program, source):
        cost = self.cost
        if self.previous is not None:
            plan, before, answers = self.previous
            if program is plan and source is before:
                cost.jobs += 1
                cost.repeats += 1
                return answers
            if (program is plan and len(source) == len(before)
                    and (not source or len(source[-1].rows) == len(before[-1].rows))):
                cost.jobs += 1
                result = tuple(_update(program, p, before[p], page, answers[p], cost)
                               for p, page in enumerate(source))
                self.previous = program, source, result
                return result
        cost.cold += 1
        result = direct(program, source, cost)
        self.previous = program, source, result
        return result


# Three ordinary transformations with different input and output types.
def render(i, text, tag):
    body = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<{tag} id="row-{i}">{body}</{tag}>'


def bounds(i, points, scale):
    xs, ys = zip(*points)
    return tuple(scale * v for v in (min(xs), min(ys), max(xs), max(ys)))


def invoice(i, order, tax_percent):
    subtotal = sum(price * qty for price, qty in order)
    return subtotal + (subtotal * tax_percent + 50) // 100


def examples():
    yield "text", render, "p", "li", lambda n: f"note <{n}> & notes"
    yield "drawing", bounds, 2, 3, lambda n: ((n, 7), (n + 3, -n), (n - 1, n))
    yield "billing", invoice, 5, 8, lambda n: ((n + 100, 2), (300, 1 + n % 7))


def trace(fn, option, change, row, build):
    n = 32 * WIDTH
    plan = Program(fn, option)
    base = load(tuple(row(i) for i in range(n)), build)
    yield "first", plan, base
    yield "repeat", plan, base
    local = revise(base, [(i, row(n + i)) for i in range(4)], build)
    yield "cluster", plan, local
    stripe = revise(local, [(i, row(2*n + i)) for i in range(0, n, WIDTH)], build)
    yield "stripe", plan, stripe
    restore = revise(stripe, [(0, row(7)), (0, stripe[0].rows[0])], build)
    yield "restore", plan, restore
    skipped = revise(restore, [(1, row(3*n))], build)
    tip = revise(skipped, [(2, row(4*n))], build)
    yield "gap", plan, tip
    fork = revise(restore, [(3, row(5*n))], build)
    yield "fork", plan, fork
    plan = Program(fn, change)
    yield "options", plan, fork
    dense = revise(fork, [(i, row(6*n + i)) for i in range(n) if i % WIDTH < 17], build)
    yield "dense", plan, dense
    fresh = load(tuple(row(i) for i in range(n)), build)
    yield "reload", plan, fresh


def demo():
    for name, fn, option, change, row in examples():
        build, baseline, engine = Build(), Work(), Reuse()
        saved = []
        before = 0
        counts = []
        for label, plan, source in trace(fn, option, change, row, build):
            expected = direct(plan, source, baseline)
            actual = engine.apply(plan, source)
            assert actual == expected, (name, label)
            saved.append((actual, expected))
            counts.append((label, engine.cost.calls - before))
            before = engine.cost.calls
        assert all(a == b for a, b in saved)
        print(name, counts)
        print("source", build)
        print("direct", baseline)
        print("reuse ", engine.cost)


if __name__ == "__main__":
    demo()
