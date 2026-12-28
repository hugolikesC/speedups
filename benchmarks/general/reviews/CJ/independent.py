"""Editor replay. Supply an optional directory containing the reviewed experiment.py."""

from bisect import bisect_right
from dataclasses import dataclass
from itertools import product
import sys


@dataclass(frozen=True)
class Move:
    line: int
    dest = 0

    def apply(self, state):
        state[0] = self.line
        return 1

    def writes(self):
        return 1

    def before(self, live, writes):
        return live & ~writes


@dataclass(frozen=True)
class Locate:
    dest: int
    offset: int
    starts: tuple

    def apply(self, state):
        # Count state reads/writes plus inspected entries in the line index.
        j = state[0]
        x, a = self.offset, self.starts
        n = len(a) - 1
        work = 2
        if 0 <= j < n:
            left, right = a[j], a[j + 1]
            work += 2
            if left <= x < right:
                state[self.dest] = (j, x - left)
                return work

        lo, hi, start = 0, n, 0
        while hi - lo > 1:
            mid = (lo + hi) // 2
            pos = a[mid]
            work += 1
            if pos <= x:
                lo, start = mid, pos
            else:
                hi = mid
        state[self.dest] = (lo, x - start)
        return work

    def writes(self):
        return 1 << self.dest

    def before(self, live, writes):
        # A validated hint never affects the answer.
        return live & ~writes


class GuardedLocate(Locate):
    def before(self, live, writes):
        # The hint can affect work. Preserve it for every retained lookup.
        return (live & ~writes) | 1


def oracle(initial, ops, outputs):
    state = list(initial)
    for op in ops:
        if op.dest == 0:
            state[0] = op.line
        else:
            j = bisect_right(op.starts, op.offset) - 1
            state[op.dest] = (j, op.offset - op.starts[j])
    return tuple(state[i] for i in outputs)


def replay(initial, ops, outputs, mode):
    # Independent single-destination baseline. No masks, panels or quota.
    visits = kept = 0
    selected = ops
    if mode != "direct":
        needed = set(outputs)
        stack = []
        while needed and visits < len(ops):
            op = ops[-1 - visits]
            visits += 1
            if op.dest in needed:
                needed.remove(op.dest)
                if mode == "reads" and op.dest != 0:
                    needed.add(0)
                stack.append(op)
        kept = len(stack)
        selected = reversed(stack)
    state = list(initial)
    units = sum(op.apply(state) for op in selected)
    answer = tuple(state[i] for i in outputs)
    return answer, (len(ops) if mode == "direct" else kept, units, visits, kept, kept)


def index(power):
    starts = [0]
    for i in range(1 << power):
        starts.append(starts[-1] + 64 + (37 * i % 91))
    return tuple(starts)


def scroll(starts, kind, q=15, panels=1, distant=False, dense=False):
    # A navigation log followed by offset-to-line queries for annotations.
    # Cursor events are supplied by the editor. No query result is precomputed.
    initial = (-1,) + ((-1, -1),) * q
    ops = []
    for group in range(panels):
        focus = 128 + 128 * group
        moves = 1 if dense else 128 - q
        ops.extend(Move(i) for i in range(focus - moves + 1, focus + 1))
        for dest in range(1, q + 1):
            x = starts[focus + int(distant)] + 3 * dest
            ops.append(kind(dest, x, starts))
    outputs = (q,) + tuple(range(1, q + 1)) + (1,)
    if dense:
        outputs += (0,)
    return initial, tuple(ops), outputs


def reviewed(target, initial, ops, outputs, **settings):
    answer, c = target.demand(initial, ops, outputs, **settings)
    assert c.calls + c.probes + c.dropped == len(ops) + c.kept
    assert c.calls + c.probes + c.kept <= len(ops) + 2 * (len(ops) // settings.get("divisor", 8))
    return answer, (c.calls, c.units, c.probes, c.kept, c.peak)


def demo(target):
    saved = []
    print("case mode calls payload visits kept peak")
    cases = (("near-8", 8, {}), ("near-12", 12, {}), ("near-16", 16, {}),
             ("distant", 12, dict(distant=True)), ("cliff", 12, dict(q=16)),
             ("repeated", 12, dict(panels=4)), ("dense", 12, dict(dense=True)))
    for name, power, args in cases:
        starts = index(power)
        initial, ops, outputs = scroll(starts, Locate, **args)
        _, guarded, _ = scroll(starts, GuardedLocate, **args)
        expected = oracle(initial, ops, outputs)
        results = {mode: replay(initial, ops, outputs, mode)
                   for mode in ("direct", "values", "reads")}
        if target:
            results["panels"] = reviewed(target, initial, ops, outputs)
            results["guard"] = reviewed(target, initial, guarded, outputs)
            assert results["guard"][1][1] <= results["direct"][1][1]
            if name.startswith("near"):
                assert results["panels"][1][:2] == (15, 15 * (power + 2))
                assert results["guard"][1][:2] == (16, 61)
        for mode, (answer, counts) in results.items():
            assert answer == expected, (name, mode)
            saved.append((answer, expected))
            print(name, mode, *counts)
    assert all(answer == expected for answer, expected in saved)


def small(target, kind):
    starts = (0, 2, 5, 9)
    initial = (-1, (-1, -1), (-1, -1))
    alphabet = (Move(1), Move(0), kind(1, 2, starts), kind(2, 8, starts))
    checked = 0
    for ops in product(alphabet, repeat=4):
        for outputs in ((), (0,), (2, 1, 2), (1, 0, 2)):
            want = oracle(initial, ops, outputs)
            answer, direct = replay(initial, ops, outputs, "direct")
            assert answer == want
            for mode in ("values", "reads"):
                answer, counts = replay(initial, ops, outputs, mode)
                assert answer == want
                if mode == "reads":
                    assert counts[1] <= direct[1]
            if target:
                for panel, divisor in ((4, 1), (4, 2), (2, 2)):
                    answer, counts = reviewed(target, initial, ops, outputs,
                                              panel=panel, divisor=divisor)
                    assert answer == want
                    if kind is GuardedLocate:
                        assert counts[1] <= direct[1]
            checked += 1
    print(kind.__name__, "program/projection pairs checked", checked)


if __name__ == "__main__":
    target = None
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        import experiment as target
    demo(target)
    small(target, Locate)
    small(target, GuardedLocate)
