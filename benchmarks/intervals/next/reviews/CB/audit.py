"""Check two trusted interval implementations with an editable print layout."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Opaque:
    __slots__ = ('data',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'data', value)

    def reject(self, *args):
        raise AssertionError('opaque value accessed by the evaluator')

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = reject
    __bool__ = __setattr__ = __delattr__ = reject


EMPTY = (0, 0, 0, 0, 0, (), ())
MAX = 2**63 - 1


def callbacks(height):
    def scan(piece, offset, row):
        assert type(piece) is tuple and piece
        pages = wasted = page_sum = ink = 0
        marks = []
        for i, item in enumerate(piece, offset):
            lines, units = item.data
            if row + lines > height:
                wasted += height - row
                pages += 1
                row = 0
            page_sum += pages
            ink += units
            marks.append((i, row, units))
            row += lines
            if row == height:
                row = 0
                pages += 1
        return row, Opaque((len(piece), pages, wasted, page_sum, ink,
                            tuple(marks[:3]), tuple(marks[-3:])))

    def join(left, right):
        n, p, w, s, ink, first, last = left.data
        m, q, v, t, dye, start, end = right.data
        return Opaque((n + m, p + q, w + v, s + t + p * m, ink + dye,
                       (first + start)[:3], (last + end)[-3:]))

    return scan, join, Opaque(EMPTY)


def interval(sheet, items, lo, hi, cursor):
    # An absolute line number, independent of the callback summary.
    marks = []
    skipped = pages = ink = 0
    for index in range(lo, hi):
        lines, units = items[index].data
        end = cursor + lines - 1
        if cursor // sheet != end // sheet:
            gap = sheet - cursor % sheet
            cursor += gap
            skipped += gap
        pages += cursor // sheet
        marks.append((index, cursor % sheet, units))
        ink += units
        cursor += lines
    turns, row = divmod(cursor, sheet)
    return row, (hi - lo, turns, skipped, pages, ink,
                 tuple(marks[:3]), tuple(marks[-3:]))


def identical(sheet, items, index, count, row):
    # Count groups on paper, including the partially occupied first page.
    lines, units = items[index].data
    first = min(count, (sheet - row) // lines)
    per_page = sheet // lines
    if count == first:
        turns, end = divmod(row + lines * first, sheet)
        skipped = page_sum = 0
    else:
        full, tail = divmod(count - first - 1, per_page)
        tail += 1
        turns = 1 + full + int(tail * lines == sheet)
        end = tail * lines % sheet
        skipped = sheet - row - first * lines + full * (sheet % lines)
        page_sum = per_page * full * (full + 1) // 2 + (full + 1) * tail

    def mark(i):
        pos = row + i * lines if i < first else ((i - first) % per_page) * lines
        return index, pos, units

    return end, (count, turns, skipped, page_sum, units * count,
                 tuple(map(mark, range(min(count, 3)))),
                 tuple(map(mark, range(max(0, count - 3), count))))


def exact(value, expected):
    if type(value) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(value) == len(expected) and all(exact(x, y) for x, y in zip(value, expected))
    return value == expected


def verify(reply, expected, step):
    if expected is None:
        assert reply is None, step
        return
    assert type(reply) is tuple and len(reply) == 2 and type(reply[1]) is Opaque, step
    got = reply[0], reply[1].data
    assert exact(got, expected), (step, got, expected)


def run(base, candidate, sheet, contents, requests):
    initial = tuple(Opaque(item) for item in contents)
    args = initial, *callbacks(sheet)
    engines = (base(*args, width=4, states=sheet),
               candidate.make(base, *args, width=4, states=sheet))
    current = list(initial)
    totals, saved = Counter(), []
    for number, (method, *params) in enumerate(requests):
        totals[method] += 1
        expected = None
        if method == 'query':
            expected = interval(sheet, current, *params)
        elif method == 'repeat':
            expected = identical(sheet, current, *params)
        elif method == 'replace':
            edits = tuple((i, Opaque(item)) for i, item in params[0])
            for i, item in edits:
                current[i] = item
            params = (edits,)
        else:
            assert method == 'clear'
        for name, engine in zip(('base', 'candidate'), engines):
            step = name, sheet, number, method, params[:3]
            reply = getattr(engine, method)(*params)
            verify(reply, expected, step)
            if expected is not None:
                if expected[1][0] == 0:
                    assert reply[1] is args[3], step
                saved.append((reply, expected, step))
    assert tuple(item.data for item in initial) == contents
    return totals, saved


def ordinary(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    def item():
        return 1 + pick(8), 1 + pick(90)

    contents = tuple(item() for _ in range(35))
    ops = [('query', 0, 35, 1), ('query', 1, 34, 2), ('query', 0, 35, 2),
           ('repeat', 34, MAX, 4), ('query', 35, 35, 12), ('replace', ()),
           ('replace', ((34, (1, 3)), (34, (5, 7)))), ('repeat', 34, MAX, 4),
           ('query', 0, 35, 2), ('clear',), ('query', 0, 35, 2)]
    for _ in range(55):
        r = pick(10)
        if r < 4:
            lo, hi = sorted((pick(36), pick(36)))
            ops.append(('query', lo, hi, pick(13)))
        elif r < 7:
            ops.append(('repeat', pick(35), pick(101), pick(13)))
        elif r < 9:
            ops.append(('replace', tuple((pick(35), item()) for _ in range(1 + pick(4)))))
        else:
            ops.append(('clear',))
    return contents, ops


def adversarial(sheet):
    # A two-line item in an even-height sheet has even states on the cycle.
    # The odd states enter the cycle at row 2, one step after anchor 0.
    p = sheet // 2
    items = ((2, 9),) * 19
    ops = [('query', 0, 19, 1), ('query', 1, 18, 0), ('query', 0, 19, 2)]
    ops.extend(('repeat', 6, n, 0) for n in (0, 1, 32, 63, 4 * p))
    ops.append(('repeat', 6, 4 * p, 1))
    for start, distance in ((4, p - 2), (2, p - 1), (sheet - 1, p), (1, 2 * p - 1)):
        for extra in (-1, 0, 1, p - 1, p, p + 1):
            ops.append(('repeat', 6, distance + extra, start))
    # Cross both exact-lap and recent-result cache capacities.
    ops.extend(('repeat', 6, i * p + i % 7, 0) for i in range(1, 69))
    ops += [('repeat', 6, 4 * p, 1), ('repeat', 7, 4 * p, 1),
            ('replace', ((6, (2, 3)), (18, (5, 2)), (6, (7, 99)))),
            ('repeat', 6, 4 * p, 1), ('repeat', 7, 4 * p, 1),
            ('query', 0, 19, 2), ('clear',), ('query', 0, 19, 2),
            ('repeat', 7, 4 * sheet, 1), ('repeat', 7, p + 3, 2),
            ('replace', tuple((i, (1, 7)) for i in range(0, 19, 4))),
            ('query', 0, 19, 2), ('repeat', 6, 4 * p, 1)]
    return items, ops


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(base_path, candidate_path):
    base = load('original_interval', base_path).Interval
    candidate = load('tested_candidate', candidate_path)
    jobs = [(13, *ordinary(s)) for s in (1, 2)]
    jobs += [(h, *adversarial(h)) for h in (256, 258)]
    # One line per sheet gives a single state and advances a page per item.
    jobs.append((1, ((1, 5),) * 17, [
        ('query', 0, 17, 0), ('query', 1, 16, 0), ('query', 0, 16, 0),
        ('repeat', 16, MAX, 0), ('replace', ((16, (1, 7)),)),
        ('repeat', 16, MAX, 0), ('query', 0, 17, 0), ('clear',),
        ('query', 3, 17, 0), ('repeat', 0, 0, 0)]))
    jobs.append((1, (), [('query', 0, 0, 0), ('replace', ()), ('clear',)]))
    saved, total = [], Counter()
    for sheet, items, requests in jobs:
        counts, replies = run(base, candidate, sheet, items, requests)
        total.update(counts)
        saved.extend(replies)
    for reply, expected, step in saved:
        verify(reply, expected, step)
    print('PASS per engine', dict(total), 'saved replies', len(saved))


if __name__ == '__main__':
    main(*sys.argv[1:])
