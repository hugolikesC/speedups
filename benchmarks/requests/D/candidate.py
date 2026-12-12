"""Demand-driven reuse by sharing edit masks across flattened input traces."""

from math import isqrt


class _Group:
    __slots__ = ("changed",)

    def __init__(self, changed=0):
        self.changed = changed


class _Cell:
    __slots__ = ("value", "inputs", "group")


class _Sparse(dict):
    def __init__(self, default):
        self.default = default

    def __missing__(self, key):
        return self.default


def _table(count, default):
    return [default] * count if count <= 16384 else _Sparse(default)


class _Engine:
    __slots__ = ("values", "compute", "count", "width", "bits", "pending",
                 "expired", "plain_read", "empty", "cutoff", "plain", "busy",
                 "table", "cells", "group", "groups", "limit", "active",
                 "__weakref__")

    def __init__(self, initial, count, compute):
        self.values = list(initial)
        self.compute = compute
        self.count = count
        # Beyond this many slots, bucket collisions only cause extra work.
        n = len(initial)
        self.width = min(n, 1024)
        bits = [1 << i for i in range(self.width)]
        self.bits = bits if n <= 1024 else bits * ((n + 1023) // 1024)
        self.pending = 0
        self.expired = _Group(-1)
        self.plain_read = self.values.__getitem__
        self.empty = object()
        self.cutoff = max(1, (n + 3) // 4)
        self._reset()

    def _reset(self):
        self.plain = False
        self.busy = False
        self.table = _table(self.count, None)
        self.cells = []
        self.group = _Group()
        self.groups = [self.group]
        self.limit = 24
        self.active = 0

    def _read(self, i):
        self.active |= self.bits[i]
        return self.values[i]

    def _ask(self, q):
        cell = self.table[q]
        if cell is not None and not (cell.inputs & cell.group.changed):
            self.active |= cell.inputs
            return cell.value
        # Save the parent mask on the call stack. A cache hit above must
        # merge its complete trace too, even when no reads run this time.
        outer = self.active
        self.active = 0
        result = self.compute(q, self._read, self._ask)
        if cell is None:
            cell = self.table[q] = _Cell()
            self.cells.append(cell)
        # Replace both fields even if the scalar answer stayed equal.
        cell.value = result
        cell.inputs = self.active
        cell.group = self.group
        if outer:
            self.active |= outer
        return result

    def _invalidate(self, changed):
        for group in self.groups:
            group.changed |= changed
        self.group = _Group()
        if len(self.groups) >= self.limit:
            # Fold survivors into the new group. Every stale cell has at
            # least one dependency, so the all-ones mask keeps it stale.
            for cell in self.cells:
                if cell.inputs & cell.group.changed:
                    cell.group = self.expired
                    cell.value = None
                else:
                    cell.group = self.group
            self.groups.clear()
            self.limit = max(16, isqrt(len(self.cells)))
        self.groups.append(self.group)

    def _direct(self, q):
        value = self.table[q]
        if value is self.empty:
            self.table[q] = value = self.compute(q, self.plain_read, self._direct)
        return value

    def _stay_direct(self, edits):
        # With no retained traces, only the edit density matters. Once the
        # cutoff is reached every remaining replacement can be installed.
        need = self.cutoff
        values = self.values
        for i, value in edits.items():
            if need:
                old = values[i]
                if old is value or (type(old) is type(value) and old == value):
                    continue
                need -= 1
            values[i] = value
        if not need:
            self.table = _table(self.count, self.empty)
        elif need != self.cutoff:
            self._reset()
            return False
        return True

    def _busy(self, changed):
        if 4 * changed.bit_count() < self.width:
            return False
        # Estimate actual impact, including overlap among child traces.
        sample = self.cells[::max(1, len(self.cells) // 32)]
        hits = sum(bool(cell.inputs & changed) for cell in sample)
        return hits * 5 >= len(sample) * 3

    def apply(self, edits, requests):
        """Install edits first, then answer the entire ordered request tuple."""
        if self.plain:
            if self._stay_direct(edits):
                return tuple(map(self._direct, requests))
            changed = 0
        else:
            changed = self.pending
            if edits:
                values, bits = self.values, self.bits
                for i, value in edits.items():
                    old = values[i]
                    if old is value or (type(old) is type(value) and old == value):
                        continue
                    values[i] = value
                    changed |= bits[i]
        if not requests:
            # The slot values already changed. Only invalidation can wait.
            self.pending = changed
            return ()
        self.pending = 0

        # Outside a callback active contains the union of all observed reads.
        if changed and changed & self.active:
            busy = self._busy(changed)
            if busy and self.busy:
                # Two broad invalidations justify switching to direct reads.
                # Discard traces and never promote untraced answers back.
                self.cells.clear()
                self.groups.clear()
                self.table = _table(self.count, self.empty)
                self.plain = True
                return tuple(map(self._direct, requests))
            self.busy = busy
            self._invalidate(changed)

        out = []
        table = self.table
        for q in requests:
            cell = table[q]
            if cell is not None and not (cell.inputs & cell.group.changed):
                out.append(cell.value)
            else:
                out.append(self._ask(q))
        return tuple(out)


def make(initial, count, compute):
    """Create an independent, initially cold query engine."""
    return _Engine(initial, count, compute)
