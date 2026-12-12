"""Independent full scans, specialized loops, fixed trees and adjustment controls."""
from __future__ import annotations

from functools import reduce
from math import isqrt
from operator import index

from aggregate import Aggregate, BlockAggregate
from operations import SUM


def project(op, x):
    return op.project(x) if op.project else x


def fold(op, values):
    if not values:
        return op.identity
    return reduce(op.combine, values)


class Recompute:
    def __init__(self, records, op):
        self.data, self.op = list(records), op
        self.value = self.compute()

    def compute(self):
        data, op = self.data, self.op
        if not data:
            return op.identity
        return reduce(op.combine, map(op.project, data) if op.project else data)

    def apply(self, updates):
        data = self.data
        changed = False
        n = len(data)
        for raw, x in updates:
            i = index(raw)
            if i < 0 or i >= n:
                raise IndexError(i)
            if x != data[i]:
                data[i] = x
                changed = True
        if changed:
            self.value = self.compute()
        return self.value


class Specialized(Recompute):
    def compute(self):
        return self.op.specialized(self.data)

    def apply(self, updates):
        data = self.data
        n = len(data)
        for raw, x in updates:
            i = index(raw)
            if i < 0 or i >= n:
                raise IndexError(i)
            data[i] = x
        self.value = self.compute()
        return self.value


class CachedLeaves:
    def __init__(self, records, op):
        self.op = op
        self.data = list(map(op.project, records)) if op.project else list(records)
        self.value = fold(op, self.data)

    def apply(self, updates):
        op, data = self.op, self.data
        changed = False
        n = len(data)
        for raw, x in updates:
            i = index(raw)
            if i < 0 or i >= n:
                raise IndexError(i)
            v = project(op, x)
            if v != data[i]:
                data[i] = v
                changed = True
        if changed:
            self.value = fold(op, data)
        return self.value


class PointTree:
    """Flat fixed tree. Apply writes one by one, pruning equal parents."""
    def __init__(self, records, op):
        self.op = op
        self.n = n = len(records)
        self.base = base = 1 << max(0, n-1).bit_length()
        a = [op.identity] * (2*base)
        a[base:base+n] = list(map(op.project, records)) if op.project else records
        combine = op.combine
        for i in range(base-1, 0, -1):
            a[i] = combine(a[2*i], a[2*i + 1])
        self.tree = a

    @property
    def value(self):
        return self.tree[1]

    def apply(self, updates):
        a, op, base = self.tree, self.op, self.base
        combine = op.combine
        n = self.n
        for raw, x in updates:
            i = index(raw)
            if i < 0 or i >= n:
                raise IndexError(i)
            p = i + base
            v = project(op, x)
            if v == a[p]:
                continue
            a[p] = v
            p //= 2
            while p:
                v = combine(a[p*2], a[p*2+1])
                if v == a[p]:
                    break
                a[p] = v
                p //= 2
        return a[1]


class BlockScan:
    """Specialized summaries of square-root blocks, then a fold of all blocks."""
    def __init__(self, records, op, width=None):
        self.data = list(records)
        self.op = op
        self.width = b = width or max(1, isqrt(len(records)))
        self.blocks = [self._slice(i) for i in range((len(records)+b-1)//b)]
        self.value = fold(op, self.blocks)

    def _slice(self, j):
        data, b = self.data, self.width
        a, end = j*b, min(len(data), (j+1)*b)
        return self.op.specialized(data[a:end])

    def apply(self, updates):
        touched = set()
        data, b = self.data, self.width
        n = len(data)
        for raw, x in updates:
            i = index(raw)
            if i < 0 or i >= n:
                raise IndexError(i)
            data[i] = x
            touched.add(i//b)
        changed = False
        for j in touched:
            v = self._slice(j)
            if v != self.blocks[j]:
                self.blocks[j] = v
                changed = True
        if changed:
            self.value = fold(self.op, self.blocks)
        return self.value


class BlockPointTree:
    """Specialized block scans under an independent fixed point tree."""
    def __init__(self, records, op, width=16):
        self.n = len(records)
        self.scan = op.specialized
        self.width = b = width
        self.blocks = [records[i:i+b] for i in range(0, self.n, b)]
        self.dirty = [False] * len(self.blocks)
        summaries = [self.scan(block) for block in self.blocks]
        self.tree = PointTree(summaries, op._replace(project=None))

    @property
    def value(self):
        return self.tree.value

    def apply(self, updates):
        blocks, b, dirty = self.blocks, self.width, self.dirty
        touched = []
        n = self.n
        for raw, x in updates:
            i = index(raw)
            if i < 0 or i >= n:
                raise IndexError(i)
            j = i//b
            blocks[j][i % b] = x
            if not dirty[j]:
                touched.append(j)
                dirty[j] = True
        for j in touched:
            dirty[j] = False
        return self.tree.apply((j, self.scan(blocks[j])) for j in touched)


class BlockLocalTree(BlockPointTree):
    """Fixed point control, also caching the most recent block."""
    def apply(self, updates):
        blocks, b, dirty = self.blocks, self.width, self.dirty
        touched = []
        n = self.n
        start = stop = 0
        for raw, x in updates:
            i = index(raw)
            if start <= i < stop:
                block[i-start] = x
                continue
            if i < 0 or i >= n:
                raise IndexError(i)
            j = i//b
            block = blocks[j]
            start = j*b
            stop = start + len(block)
            block[i-start] = x
            if not dirty[j]:
                touched.append(j)
                dirty[j] = True
        for j in touched:
            dirty[j] = False
        return self.tree.apply((j, self.scan(blocks[j])) for j in touched)


class SumDelta(Specialized):
    def apply(self, updates):
        data, value = self.data, self.value
        n = len(data)
        for raw, x in updates:
            i = index(raw)
            if i < 0 or i >= n:
                raise IndexError(i)
            value += x - data[i]
            data[i] = x
        self.value = value
        return value


def methods(op):
    def tree(records, adaptive=True):
        return Aggregate(records, op.combine, op.identity, project=op.project,
                         adaptive=adaptive)

    controls = {
        "full": lambda a: Recompute(a, op),
        "leaves": lambda a: CachedLeaves(a, op),
        "specialized": lambda a: Specialized(a, op),
        "point_tree": lambda a: PointTree(a, op),
        "dirty_tree": lambda a: tree(a, False),
        "blocks_sqrt": lambda a: BlockScan(a, op),
        "blocks16": lambda a: BlockScan(a, op, 16),
        "blocks32": lambda a: BlockScan(a, op, 32),
        "block_point": lambda a: BlockPointTree(a, op),
        "block_point32": lambda a: BlockPointTree(a, op, 32),
        "block_local32": lambda a: BlockLocalTree(a, op, 32),
        "adaptive": tree,
        "blocked": lambda a: BlockAggregate(a, op.combine, op.identity, op.specialized),
    }
    if op is SUM:
        controls["sum_delta"] = lambda a: SumDelta(a, op)
    return controls
