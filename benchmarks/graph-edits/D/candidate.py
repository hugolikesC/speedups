"""Exact incremental updates for a fixed DAG of pure Python functions."""

from functools import reduce
from itertools import compress
from operator import itemgetter, or_


# Each scheduling mask has one bit per operation in a bounded block.
_LIMIT = 4096
_FLAGS = bytes.maketrans(b"01", b"\x00\x01")


def _compile(initial, nodes, targets):
    m = len(initial)
    size = m + len(nodes)
    wanted = bytearray(size)
    for target in targets:
        wanted[target] = 1
    used = wanted.copy()
    for j in range(len(nodes) - 1, -1, -1):
        if used[m + j]:
            for p in nodes[j][1]:
                used[p] = 1

    # Evaluate once and exclude all input-independent subgraphs from replay.
    state = list(initial) + [None] * len(nodes)
    dynamic = bytearray(size)
    dynamic[:m] = b"\x01" * m
    ops = []
    for i, (fn, parents) in enumerate(nodes, m):
        if not used[i]:
            continue
        count = len(parents)
        if not count:
            state[i] = fn()
            continue
        # The last two slots distinguish unary, binary and ternary calls.
        # Larger calls use a gather operation that preserves repetitions.
        if count == 1:
            a, b, c = parents[0], None, None
            state[i] = fn(state[a])
            live = dynamic[a]
        elif count == 2:
            a, b = parents
            c = None
            state[i] = fn(state[a], state[b])
            live = dynamic[a] or dynamic[b]
        elif count == 3:
            a, b, c = parents
            state[i] = fn(state[a], state[b], state[c])
            live = dynamic[a] or dynamic[b] or dynamic[c]
        else:
            a, b, c = itemgetter(*parents), -1, -1
            state[i] = fn(*a(state))
            live = any(map(dynamic.__getitem__, parents))
        if live:
            dynamic[i] = 1
            ops.append((i, fn, a, b, c))
    return state, wanted, ops


def _sweep(ops, state):
    for dest, fn, a, b, c in ops:
        if b is None:
            state[dest] = fn(state[a])
        elif c is None:
            state[dest] = fn(state[a], state[b])
        elif c >= 0:
            state[dest] = fn(state[a], state[b], state[c])
        else:
            state[dest] = fn(*a(state))


class _Block:
    def __init__(self, ops, nodes, m):
        self.ops = ops
        # An earlier operation gets a more significant bit. Pop the
        # highest pending bit to finalize parents before their children.
        direct, scope = {}, {}
        sparse = []
        bit = 1
        for i, fn, a, b, c in reversed(ops):
            sparse.append((i, fn, a, b, c, bit, direct.pop(i, 0)))
            family = bit | scope.pop(i, 0)
            for p in nodes[i - m][1]:
                direct[p] = direct.get(p, 0) | bit
                scope[p] = scope.get(p, 0) | family
            bit <<= 1
        self.sparse = sparse
        size = len(ops)
        self.full = (1 << size) - 1
        # Only external sources remain. Pack both sets into a single OR
        # per changed source, with direct children above all descendants.
        self.masks = {p: (bits << size) | scope[p] for p, bits in direct.items()}

    def run(self, state, wanted, trigger):
        size = len(self.ops)
        possible = trigger & self.full
        pending = trigger >> size
        count = possible.bit_count()
        # Negative keeps the ordered sparse traversal. Zero starts a sweep.
        # A positive value counts down changed outputs before switching.
        probe = -1
        if count >= 8 and count * 10 >= size:
            probe = 0 if pending.bit_count() * 3 >= count * 2 else 4
        refresh = False
        sparse = self.sparse
        while pending:
            if probe == 0:
                # No operation preceding the first pending bit can change.
                # Replay the structurally reachable part of the suffix.
                left = pending.bit_length()
                suffix = (1 << left) - 1
                mask = possible & suffix
                if mask == suffix:
                    ops = self.ops if left == size else self.ops[size - left:]
                else:
                    # compress needs byte values 0 and 1, not ASCII 48 and 49.
                    flags = format(mask, f"0{size}b").encode("ascii").translate(_FLAGS)
                    ops = compress(self.ops, flags)
                _sweep(ops, state)
                return True
            i, fn, a, b, c, bit, children = sparse[pending.bit_length() - 1]
            pending ^= bit
            if b is None:
                value = fn(state[a])
            elif c is None:
                value = fn(state[a], state[b])
            elif c >= 0:
                value = fn(state[a], state[b], state[c])
            else:
                value = fn(*a(state))
            old = state[i]
            if old is value or (type(old) is type(value) and old == value):
                probe = -1
                continue
            state[i] = value
            pending |= children
            if wanted[i]:
                refresh = True
            if probe > 0:
                probe -= 1
        return refresh


class _Graph:
    def __init__(self, initial, nodes, targets):
        m = len(initial)
        self.state, self.wanted, ops = _compile(initial, nodes, targets)
        self.targets = targets
        self.pick = itemgetter(*targets) if len(targets) > 1 else None
        self.answer = self._read()

        # Most graphs use one block. Larger ones exchange changed values
        # only at edges crossing a block boundary.
        if len(ops) <= _LIMIT:
            self.block = _Block(ops, nodes, m)
            self.masks = [self.block.masks.get(i, 0) for i in range(m)]
            self.all_inputs = None
        else:
            self.block = None
            self.blocks = [_Block(ops[i:i + _LIMIT], nodes, m)
                           for i in range(0, len(ops), _LIMIT)]
            needed = set()
            for block in reversed(self.blocks):
                block.exports = [op[0] for op in block.ops if op[0] in needed]
                needed.update(block.masks)

    def _read(self):
        if self.pick:
            return self.pick(self.state)
        return (self.state[self.targets[0]],) if self.targets else ()

    def apply(self, edits):
        if not edits:
            return self.answer
        if self.block is None:
            return self._many(edits)
        state, wanted = self.state, self.wanted
        masks = self.masks
        if len(edits) == len(masks) >= 16:
            # For full replacements, a single union can cover every input.
            changed = []
            for i, value in edits.items():
                old = state[i]
                if old is value or (type(old) is type(value) and old == value):
                    continue
                state[i] = value
                changed.append(i)
            if not changed:
                return self.answer
            if len(changed) == len(masks):
                if self.all_inputs is None:
                    self.all_inputs = reduce(or_, masks, 0)
                trigger = self.all_inputs
            else:
                trigger = 0
                for i in changed:
                    trigger |= masks[i]
            refresh = True
        else:
            trigger = 0
            refresh = False
            for i, value in edits.items():
                old = state[i]
                if old is value or (type(old) is type(value) and old == value):
                    continue
                state[i] = value
                trigger |= masks[i]
                if wanted[i]:
                    refresh = True
        if trigger:
            # Always execute the schedule even if a target input changed.
            refresh |= self.block.run(state, wanted, trigger)
        if refresh:
            self.answer = self._read()
        return self.answer

    def _many(self, edits):
        state, wanted = self.state, self.wanted
        changed = set()
        for i, value in edits.items():
            old = state[i]
            if old is value or (type(old) is type(value) and old == value):
                continue
            state[i] = value
            changed.add(i)
        if not changed:
            return self.answer
        refresh = any(map(wanted.__getitem__, changed))
        for block in self.blocks:
            incoming = block.masks.keys() & changed
            if not incoming:
                continue
            trigger = 0
            for i in incoming:
                trigger |= block.masks[i]
            before = [state[i] for i in block.exports]
            refresh |= block.run(state, wanted, trigger)
            for i, old in zip(block.exports, before):
                value = state[i]
                if type(old) is not type(value) or old != value:
                    changed.add(i)
        if refresh:
            self.answer = self._read()
        return self.answer


def make(initial, nodes, targets):
    """Build an independent stream. The first empty edit returns its initial targets."""
    return _Graph(initial, nodes, targets)
