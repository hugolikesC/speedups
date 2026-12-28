"""Does short-circuit reordering beat an indexed dependency check?"""

from collections import Counter
from dataclasses import astuple, dataclass
from itertools import chain
from random import Random


@dataclass
class Work:
    inserts: int = 0       # dependency index entries written, including replacement
    copies: int = 0        # rule references copied into tuple blocks or a flat tuple
    size_tests: int = 0
    samples: int = 0
    wins: int = 0
    sort_keys: int = 0
    extra: int = 0         # disjointness calls beyond one per batch


def _index(keys, work):
    view = dict.fromkeys(keys).keys()
    work.inserts += len(view)
    return view


def schedule(deps, batches, *, dual=True, width=8, n=32):
    """Fixed distinct dependencies, iterable of stable dictionary key views.

    Compare the tuple scheduler (dual=False) with an ordered index that
    learns only on batches larger than the dependency list. Use whole blocks.
    """
    m = len(deps)
    assert m and m % width == 0 and n > 0
    work = Work()
    plan = _index(deps, work) if dual else deps
    stream = iter(batches)
    out = []
    blocks = None
    for batch in stream:
        if dual:
            work.size_tests += 1
            if len(batch) <= m:
                out.append(not plan.isdisjoint(batch))
                continue
        if blocks is None:
            blocks = [deps[j:j + width] for j in range(0, m, width)]
            work.copies += m
            counts = [0] * len(blocks)
        for j, block in enumerate(blocks):
            if not batch.isdisjoint(block):
                counts[j] += 1
                work.wins += 1
                out.append(True)
                break
        else:
            out.append(False)
        work.extra += j
        work.samples += 1
        if work.samples == n:
            work.sort_keys = len(blocks)
            order = sorted(range(len(blocks)), key=counts.__getitem__, reverse=True)
            if all(i == j for i, j in enumerate(order)):
                break
            counts = [0] * len(blocks)
        elif work.samples == 2 * n:
            bound = sum((old - new) * width * counts[old]
                        for new, old in enumerate(order))
            if bound > 0:
                ordered = chain.from_iterable(blocks[j] for j in order)
                if dual:
                    plan = _index(ordered, work)
                else:
                    plan = tuple(ordered)
                    work.copies += m
            break

    if dual:
        for batch in stream:
            out.append(not plan.isdisjoint(batch))
    else:
        for batch in stream:
            out.append(not batch.isdisjoint(plan))
    return out, work


def marginal(deps, batches, n=32):
    """Competing plan with exact per-key marginal frequencies on large batches."""
    work = Work()
    plan = _index(deps, work)
    counts = Counter()
    stream = iter(batches)
    out = []
    for batch in stream:
        work.size_tests += 1
        if len(batch) <= len(deps):
            out.append(not plan.isdisjoint(batch))
            continue
        matches = plan & batch
        out.append(bool(matches))
        counts.update(matches)
        work.wins += len(matches)
        work.samples += 1
        if work.samples == n:
            ranked = sorted(deps, key=lambda key: counts.get(key, 0), reverse=True)
            work.sort_keys = work.copies = len(deps)
            plan = _index(ranked, work)
            break
    for batch in stream:
        out.append(not plan.isdisjoint(batch))
    return out, work


def evaluate(method, deps, batches):
    if method in ('tuple-fit', 'dual'):
        return schedule(deps, batches, dual=method == 'dual')
    if method == 'marginal':
        return marginal(deps, batches)
    work = Work()
    if method == 'tuple':
        return [not b.isdisjoint(deps) for b in batches], work
    if method == 'native':
        plan = _index(deps, work)
    elif method == 'reverse':
        plan = frozenset(deps)
        work.inserts = len(plan)
    else:
        raise ValueError(method)
    return [not plan.isdisjoint(b) for b in batches], work


def changes(family, seed):
    draw = Random(seed).random

    def pick(k):
        return int(k * draw())

    period = {'mixed': 4, 'drift': 4, 'rare': 32, 'mixed-bundle': 2}.get(family, 1)
    bundled = family.endswith('bundle')
    dense = 0
    for i in range(512):
        if family == 'small' or i % period:
            size = pick(6)
            hits = (pick(8),) if size and pick(4) == 0 else ()
        else:
            size = 97 + pick(32)
            k = pick(16)
            if family == 'drift' and dense >= 64:
                hits = (0,)
            elif family == 'front':
                hits = (76,)
            elif k < 8:
                hits = tuple(range(72, 96)) if bundled else (76, 91)
            elif k < 12:
                hits = (55,)
            elif k < 14:
                hits = (33, 37) if bundled else (33, 83)
            else:
                hits = ()
            dense += 1
        items = list(range(1000 + 128 * i, 1000 + 128 * i + size))
        if hits:
            start = 0 if family == 'front' else pick(size - len(hits) + 1)
            items[start:start + len(hits)] = hits
        yield items


class Key:
    """Distinct objects with unique nonnegative hashes per logical file ID."""

    __slots__ = ('number', 'calls')

    def __init__(self, number, calls):
        self.number = number
        self.calls = calls

    def __hash__(self):
        self.calls[0] += 1
        return self.number

    def __eq__(self, other):
        self.calls[1] += 1
        return self.number == other.number


def trial(family, seed):
    calls = [0, 0]
    deps = tuple(Key(i, calls) for i in range(96))
    batches, expected = [], []
    for files in changes(family, seed):
        expected.append(any(i < 96 for i in files))
        batches.append(dict.fromkeys(Key(i, calls) for i in files).keys())
    common = sum(map(len, batches))
    assert calls == [common, 0]
    print(family, seed, 'shared inserts', common, 'hits', sum(expected))
    saved = []
    for method in ('tuple', 'reverse', 'native', 'tuple-fit', 'marginal', 'dual'):
        calls[:] = [0, 0]
        answers, work = evaluate(method, deps, batches)
        assert all(type(v) is bool for v in answers) and answers == expected
        saved.append((answers, tuple(expected)))
        print(method, *calls, *astuple(work))
    return saved


def edges():
    # Equal-sized views, either argument direction, empty views and late hits.
    for n in (1, 2, 3, 4):
        deps = tuple(range(4))
        data = [(), (3,), (1, 2, 8, 9), (9, 8, 7, 0),
                (8, 7, 6, 5, 3), (1, 9, 7, 6, 5), (9, 8, 7, 6, 5)]
        batches = [dict.fromkeys(x).keys() for x in data] * 4
        expected = [bool(set(deps).intersection(b)) for b in batches]
        for dual in (False, True):
            got, _ = schedule(deps, iter(batches), width=1, n=n, dual=dual)
            assert got == expected
        view = dict.fromkeys(deps).keys()
        assert [not b.isdisjoint(view) for b in batches] == expected
        assert [not view.isdisjoint(b) for b in batches] == expected


def main():
    saved = []
    print('method hashes equalities index_writes copies size_tests samples wins sort_keys extra_calls')
    for seed in (619, 2281):
        for family in ('dense', 'mixed', 'small', 'rare', 'drift', 'front',
                       'bundle', 'mixed-bundle'):
            saved.extend(trial(family, seed))
    edges()
    for result, snapshot in saved:
        assert tuple(result) == snapshot
    print(len(saved), 'retained ordered result lists passed')


if __name__ == '__main__':
    main()
