"""Stock requirements for three sizes of reusable delivery crates."""

from itertools import accumulate
from random import Random


_EMPTY = (0, (0, 0, 0), (0, 0, 0), (0, 0, 0))
_BLOCK = 3 * 64


def _balance(changes):
    levels = list(accumulate(changes, initial=0))
    return levels[-1], min(levels), max(levels)


def scan(data):
    signed = memoryview(data).cast("b")
    return (len(data), _balance(signed[0::3]), _balance(signed[1::3]),
            _balance(signed[2::3]))


def _join(left, right):
    net, low, high = left
    delta, bottom, top = right
    return net + delta, min(low, net + bottom), max(high, net + top)


def merge(a, b):
    n, small, medium, large = a
    length, x, y, z = b
    # At an unaligned join the right fragment starts on a different size.
    phase = n % 3
    if phase == 1:
        x, y, z = z, x, y
    elif phase == 2:
        x, y, z = y, z, x
    return n + length, _join(small, x), _join(medium, y), _join(large, z)


class _Schedule:
    def __init__(self):
        self.size = -1

    def _build(self, data):
        self.size = len(data)
        self.blocks = [data[p:p+_BLOCK] for p in range(0, self.size, _BLOCK)]
        self.base = 1 << (max(1, len(self.blocks))-1).bit_length()
        tree = [_EMPTY] * (2*self.base)
        for i, block in enumerate(self.blocks, self.base):
            tree[i] = scan(block)
        for i in range(self.base-1, 0, -1):
            tree[i] = merge(tree[2*i], tree[2*i+1])
        self.tree = tree

    def apply(self, data):
        if len(data) != self.size:
            self._build(data)
            return self.tree[1]

        tree = self.tree
        pending = set()
        for i, old in enumerate(self.blocks):
            p = i * _BLOCK
            if data.startswith(old, p):
                continue
            self.blocks[i] = block = data[p:p+_BLOCK]
            node = self.base + i
            summary = scan(block)
            if tree[node] != summary:
                tree[node] = summary
                if node > 1:
                    pending.add(node // 2)

        # All pending nodes are on one level. Combine each pair only once.
        while pending:
            parents = set()
            for node in pending:
                summary = merge(tree[2*node], tree[2*node+1])
                if summary != tree[node]:
                    tree[node] = summary
                    if node > 1:
                        parents.add(node // 2)
            pending = parents
        return tree[1]


def special():
    return _Schedule()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def movement(sign):
        counts = (1 + pick(12), pick(7), pick(4))
        return bytes((sign * count) & 255 for count in counts)

    # Sixteen hours in half-hour waves. Departures dominate at opening,
    # and more vans return close to the end of the shift.
    visits = []
    for wave in range(32):
        returns = 3 if wave < 4 else 5 if wave >= 28 else 4
        for _ in range(24 + pick(9)):
            visits.append(movement(1 if pick(8) < returns else -1))

    snapshots = [b"".join(visits)]
    for _ in range(39 + pick(13)):
        for _ in range(1 + pick(4)):
            i = pick(len(visits))
            # Most changes are local. Some appointments cross several waves.
            distance = 1 + pick(32) if pick(5) else 33 + pick(100)
            j = i + distance if pick(2) else i - distance
            if not 0 <= j < len(visits):
                j = 2*i - j
            visits.insert(j, visits.pop(i))
        if pick(4) == 0:
            i = pick(len(visits))
            visits[i] = movement(1 if visits[i][0] < 128 else -1)
        snapshots.append(b"".join(visits))
    return {"Delivery crate rack planning": tuple(snapshots)}
