"""Check stateful top-k rankings and measure deferred loser maintenance."""

import importlib.util
from itertools import product
from pathlib import Path
from random import Random
import sys


def load(root):
    path = Path(root) / "speedups" / "ranking.py"
    spec = importlib.util.spec_from_file_location("reviewed_ranking", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def order(scores):
    # ID order within a score bucket is already the required tie order.
    buckets = {}
    for i, value in enumerate(scores):
        buckets.setdefault(value, []).append(i)
    return tuple(i for value in sorted(buckets, reverse=True) for i in buckets[value])


class Deferred:
    """Keep one replacement per losing ID until a possible winner change."""

    def __init__(self, module, initial, k, engine=None, forward=False):
        self.engine = module.TopK(initial, k) if engine is None else engine
        self.forward = forward
        self.source = self.engine if engine is None else engine.rank
        self.validate = module._validate_updates
        self.base = list(initial)
        self.pending = {}
        self.reply = None
        self.peak = self.copied = self.checked = 0

    def apply(self, batch):
        if self.reply is None:
            self.reply = self.engine.apply(batch)
            for i, value in batch:
                self.base[i] = value
            return self.reply
        if type(batch) is tuple and not batch:
            return self.reply

        # The validator reads old scores for rollback. We only use validation.
        self.validate(self.base, batch)
        self.checked += len(batch)
        edge = self.reply[-1]
        floor = self.base[edge]
        sync = False
        for i, value in batch:
            old = self.base[i]
            if old == value:
                continue
            if old > floor or value > floor or (i <= edge and (old == floor or value == floor)):
                sync = True
                break

        # A stricter variant passes through edits that cannot even reach
        # the reserve. A small batch of these cannot move either boundary.
        if self.forward and not sync and 4 * len(batch) < len(self.base):
            limit, last = self.source._floor, self.source._edge
            if limit is not None:
                immediate = []
                for i, value in batch:
                    high = max(value, self.base[i])
                    if high < limit or (high == limit and i > last):
                        immediate.append((i, value))
                if immediate:
                    self.engine.apply(tuple(immediate))
                    for i, value in immediate:
                        self.base[i] = value

        if sync:
            self.copied += len(self.pending)
            changes = self.pending.copy()
        else:
            changes = self.pending
        for i, value in batch:
            if value == self.base[i]:
                changes.pop(i, None)
            else:
                changes[i] = value
        if sync:
            reply = self.engine.apply(tuple(changes.items()))
            for i, value in changes.items():
                self.base[i] = value
            self.pending.clear()
            self.reply = reply
        else:
            self.peak = max(self.peak, len(changes))
        return self.reply


def exact(answer, expected):
    return (type(answer) is tuple and answer == expected
            and all(type(i) is int for i in answer))


def check_index(rank, scores, full_order):
    # This is a diagnostic of the reviewed implementation, outside the API.
    assert rank._scores == scores
    if rank._floor is None:
        assert rank._edge is None
        admitted = full_order
    else:
        cutoff = (rank._floor, -rank._edge)
        admitted = tuple(i for i in full_order if (scores[i], -i) >= cutoff)
    assert tuple(rank._front) == admitted
    if rank._keys is not None:
        assert rank._keys == {i: i - len(scores) * scores[i] for i in admitted}


def replay(module, initial, k, batches):
    rank = module.TopK(initial, k)
    lazy = Deferred(module, initial, k)
    selective = Deferred(module, initial, k, forward=True)
    scores = list(initial)
    held = []
    for step, batch in enumerate(batches):
        for i, value in batch:
            scores[i] = value
        full = order(scores)
        expected = full[:k]
        for obj in (rank, lazy, selective):
            result = obj.apply(batch)
            if not exact(result, expected) or not exact(obj.apply(()), expected):
                raise AssertionError((type(obj).__name__, len(scores), k, step,
                                      batch, result, expected))
            held.append((result, expected))
        check_index(rank, scores, full)
        for wrapper in (lazy, selective):
            assert wrapper.source._scores == wrapper.base
            assert all(wrapper.pending.get(i, value) == scores[i]
                       for i, value in enumerate(wrapper.base))
    for result, expected in held:
        assert exact(result, expected)
    return len(held) // 3


def transitions(ids):
    # For each origin, restore it after every destination in reverse ID order.
    states = list(product((-1, 0, 1), repeat=len(ids)))
    for before in states:
        restore = tuple(zip(ids, before))
        yield restore
        for after in states:
            yield tuple(zip(ids, after))
            yield restore[::-1]


def boundary_changes():
    yield ()
    yield ((31, -1), (32, 0))
    yield ((32, 1), (31, 0))
    yield tuple((i, 1) for i in range(33, 64))
    yield ((64, 1),)
    yield tuple((i, 0) for i in range(32, 48))
    yield ((48, 0),)
    yield tuple((i, 0) for i in range(49, 65))
    yield tuple((i, 1) for i in range(248, 257))
    yield tuple((i, -1) for i in range(256, 248, -1))
    yield tuple((i, 0) for i in range(64))
    yield tuple((i, 1) for i in range(65))


def mixed(initial, k, seed):
    rng = Random(seed)
    values = list(initial)
    n = len(values)
    huge = 1 << 4096
    quarter = (n + 3) // 4
    for size in (1, 8, 9, 2, 0, quarter - 1, quarter, quarter + 1, n, 3) * 3:
        ids = order(values)
        tie = values[ids[k - 1]]
        choices = (tie, tie - 1, tie + 1, 0, -1, 1, -huge, huge, huge - 1)
        changes = []
        for j, i in enumerate(rng.sample(range(n), min(n, size))):
            new = values[i] if j % 7 == 6 else rng.choice(choices)
            changes.append((i, new))
            values[i] = new
        yield tuple(changes)


def correctness(module):
    calls = 0
    for k, ids in ((1, (0, 1, 32)), (3, (2, 31, 32)), (32, (31, 63, 64))):
        calls += replay(module, (0,) * 137, k, transitions(ids))
    calls += replay(module, (0,) * 257, 16, boundary_changes())
    # Interleave replacements above, below and back across the reserve.
    # A deferred tie is canceled, then a lower ID enters on a tie.
    calls += replay(module, (9,) * 32 + (0,) * 224, 32, (
        (), ((40, 9), (52, 9), (96, 9)), ((7, 9), (100, -1)),
        ((96, -1), (40, 8), (101, -1)), ((52, 0), (105, 9)),
        ((105, 8), (0, -1)), ((0, 8),), ((0, 9), (96, 9)),
    ))
    for seed in (1, 2):
        for n, k in ((1, 1), (32, 32), (33, 2), (97, 96), (255, 5), (256, 5),
                     (257, 5), (1023, 1), (1024, 1), (1025, 17)):
            initial = tuple((5 if seed == 1 else -5) if i % 4 == 0 else 0
                            for i in range(n))
            calls += replay(module, initial, k, mixed(initial, k, seed))
    print("tie and adversarial batches per engine", calls)


def rejections(module):
    class TupleSubclass(tuple):
        pass

    initial = (7,) * 8 + (4,) * 56
    invalid = ((TypeError, TupleSubclass(())), (TypeError, [(0, 8)]),
               (TypeError, ((1, 10), (True, 0))), (TypeError, ((2, 11), (3, False))),
               (TypeError, ((0, 9), TupleSubclass((1, 0)))),
               (ValueError, ((1, 10), (64, 0))), (ValueError, ((0, -5), (-1, 2))),
               (ValueError, ((7, 99), (6,))), (ValueError, ((1, 9), (1, 8))))
    for obj in (module.TopK(initial, 8), Deferred(module, initial, 8),
                Deferred(module, initial, 8, forward=True)):
        for cold in (True, False):
            if not cold:
                assert obj.apply(((8, 7), (15, 7))) == tuple(range(8))
            def current():
                if isinstance(obj, Deferred):
                    return tuple(obj.pending.get(i, v) for i, v in enumerate(obj.base))
                return tuple(obj._scores)

            before = current()
            for error, batch in invalid:
                try:
                    obj.apply(batch)
                except error:
                    pass
                else:
                    raise AssertionError(("accepted invalid batch", batch))
                assert current() == before
            assert exact(obj.apply(()), tuple(range(8)))
        assert exact(obj.apply(((0, 4), (1, 4))), (2, 3, 4, 5, 6, 7, 8, 15))
    print("atomic rejection cases per engine", 2 * len(invalid))


class Observed:
    """Count known sort branches for the bounded examples below only."""

    def __init__(self, module, initial, k):
        self.rank = module.TopK(initial, k)
        self.calls = self.pairs = self.rebuilds = self.front_sorts = 0
        self.keys = self.slots = 0
        assert k > 1 and len(initial) < 8 * self.rank._target

    def apply(self, batch):
        r = self.rank
        self.calls += 1
        self.pairs += len(batch)
        front = r._front
        previous = r._answer
        if front is not None:
            prior = tuple(front)
            members = set(front)
            changed = [i for i, v in batch if r._scores[i] != v and i in members]
            warm = r._keys is not None
        answer = r.apply(batch)
        if r._front is not front:
            # No sampling or k=1 shortcut in these three examples.
            self.rebuilds += 1
            self.keys += len(r._scores)
        else:
            # Only use the model where membership stays fixed and there are
            # no incremental bisections. A full sort calls key once per ID.
            assert set(front) == members
            if changed:
                assert not warm or len(changed) > 8
                self.front_sorts += 1
                self.keys += len(prior)
            else:
                assert tuple(front) == prior
        if answer is not previous:
            self.slots += len(answer)
        return answer

    def stats(self):
        return (self.calls, self.pairs, self.rebuilds, self.front_sorts,
                self.keys, self.slots)


def examples():
    initial = (10,) * 1024 + (5,) * 512 + (0,) * 2560
    batches = [()]
    for turn in range(25):
        for first in range(1024, 1069, 9):
            batches.append(tuple((i, 5 if turn % 2 else 10) for i in range(first, first + 9)))
    batches.append(tuple((i, 5) for i in range(9)))
    yield "reserve ties", initial, 1024, batches

    rotating = [()] + [tuple((i, 10 + t % 2) for i in range(9, 18))
                       for t in range(1, 127)]
    yield "winner changes", initial, 1024, rotating

    initial = (10,) * 512 + (5,) * 512 + (0,) * 3072
    bursts = [()] + [tuple((i, -1) for i in range(a, a + 64))
                     for a in range(1024, 2048, 64)] + [((511, 11),)]
    yield "below reserve", initial, 512, bursts


def counts(module):
    print("core calls, core pairs, full sorts, front sorts, sort keys, new reply slots")
    for label, initial, k, batches in examples():
        base = Observed(module, initial, k)
        inside = Observed(module, initial, k)
        lazy = Deferred(module, initial, k, inside)
        fast_core = Observed(module, initial, k)
        selective = Deferred(module, initial, k, fast_core, forward=True)
        scores = list(initial)
        held = []
        for batch in batches:
            for i, v in batch:
                scores[i] = v
            held.append((base.apply(batch), lazy.apply(batch), selective.apply(batch),
                         order(scores)[:k]))
        for original, proposed, filtered, expected in held:
            assert all(exact(x, expected) for x in (original, proposed, filtered))
        print(label, "original", base.stats(), "deferred", inside.stats())
        print("selective", fast_core.stats())
        print("extra validated pairs, peak pending, copied on flush",
              [(x.checked, x.peak, x.copied) for x in (lazy, selective)])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected the speedups repository root.")
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    source = load(sys.argv[1])
    correctness(source)
    rejections(source)
    counts(source)
