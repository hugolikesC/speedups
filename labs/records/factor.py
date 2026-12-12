"""Factor shared prefixes out of existing interleaved strings or byte strings.

The result is a partition of the input. Restore row i as head + tail at its
stored index. For short rows the index objects and discovery work can cost
more than the saved payload.

For the score in factor(), each row earns its assigned head depth and each
opened head costs (k - 1) times its depth. A useful head can be extended to
the longest common prefix of its members. In sorted order this is a boundary
between adjacent rows, so the compact tree contains every candidate we need.

Let F_v(t) be the optimum below node v with ancestor depth t available.
Rows take their deepest opened head. A leaf earns t. At depth d, write
G(t) for the sum of child optima. Skipping or opening this head gives

    F_v(t) = max(G(t), G(d) - (k - 1) * d),     0 <= t <= d.

Each child function is a sum of max(t, q) terms, one per leaf, initially
q = 0. The second choice raises the low prices q to a common threshold.
It is better precisely when t is below that threshold. Prices at least d
cancel in this comparison and every ancestor's. Two heaps track the low
and high prices without a depth-by-row table. The final traversal applies
the recorded thresholds. A selected head must have at least k members
since deleting a smaller group can only improve the score or tie it.
"""

from fractions import Fraction
from heapq import heappop, heappush


def _common(a, b, known):
    """Common length after an already verified prefix, with a <= b."""
    limit = min(len(a), len(b))
    if known == limit or a[known] != b[known]:
        return known
    if b.startswith(a):
        return len(a)
    # startswith compares at an offset without copying from b. Long byte
    # slices are views, and the text comparisons copy at most 65,536 characters.
    source = memoryview(a) if type(a) is bytes and limit - known > 1024 else a
    lo, step = known, 64
    while lo < limit:
        hi = min(limit, lo + step)
        if not b.startswith(source[lo:hi], lo):
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if b.startswith(source[lo:mid], lo):
                    lo = mid
                else:
                    hi = mid
            break
        lo = hi
        step = min(2 * step, 65536)
    return lo


class _Node:
    __slots__ = ("depth", "children", "threshold", "pool")

    def __init__(self, depth):
        self.depth = depth
        self.children = []
        self.threshold = 0
        self.pool = None


def _blocks(rows, minimum, count):
    """No eligible head can cross one of these sorted block boundaries."""
    ids = [i for i, row in enumerate(rows) if len(row) >= minimum]
    if len(ids) < count:
        return
    ids.sort(key=rows.__getitem__)
    start = 0
    prefix = rows[ids[0]][:minimum]
    for stop, i in enumerate(ids):
        if rows[i].startswith(prefix):
            continue
        if stop - start >= count:
            yield ids[start:stop]
        start = stop
        prefix = rows[i][:minimum]
    if len(ids) - start >= count:
        yield ids[start:]


def _tree(rows, ids, known):
    """Only the observed shared-prefix boundaries need nodes."""
    stack = [_Node(known)]
    stack[0].children.append(ids[0])
    previous = rows[ids[0]]
    for index in ids[1:]:
        current = rows[index]
        depth = _common(previous, current, known)
        while stack[-1].depth > depth:
            stack.pop()
        if stack[-1].depth < depth:
            node = _Node(depth)
            node.children.append(stack[-1].children.pop())
            stack[-1].children.append(node)
            stack.append(node)
        stack[-1].children.append(index)
        previous = current
    return stack[0]


class _Pool:
    """Breakpoints of the subtree's best score as the ancestor depth varies."""

    __slots__ = ("size", "mass", "zeros", "cost", "live", "low", "high")

    def __init__(self, leaves):
        self.size = self.mass = self.zeros = leaves
        self.cost = 0
        self.live = {}
        self.low = []
        self.high = []

    def insert(self, key, price, count, cost):
        self.live[key] = (price, count, cost)
        heappush(self.low, (price, key))
        heappush(self.high, (-price, key))

    def merge(self, other):
        # Move the smaller subtree so each entry moves at most log2(n) times.
        if self.size < other.size:
            return other.merge(self)
        self.size += other.size
        self.mass += other.mass
        self.zeros += other.zeros
        self.cost += other.cost
        for key, values in other.live.items():
            self.insert(key, *values)
        return self

    def choose(self, key, depth, charge):
        # Each live price q represents count copies of max(ancestor, q).
        # Prices >= depth contribute equally whether we use this head or skip
        # it. They can be dropped here and at all shallower ancestors.
        while self.high and -self.high[0][0] >= depth:
            _, old = heappop(self.high)
            if old in self.live:
                _, count, cost = self.live.pop(old)
                self.mass -= count
                self.cost -= cost

        # At ancestor depth 0, opening this head beats skipping it by gain.
        # For depth t the advantage decreases by sum(max(t - q, 0)).
        gain = (self.mass - charge) * depth - self.cost
        if gain <= 0:
            return 0
        total, count = gain, self.zeros
        self.zeros = 0
        while self.low:
            price, old = self.low[0]
            if old not in self.live:
                heappop(self.low)
                continue
            if price * count >= total:
                break
            heappop(self.low)
            _, amount, cost = self.live.pop(old)
            count += amount
            total += cost
        threshold = Fraction(total, count)
        self.insert(key, threshold, count, total)
        self.cost += gain
        return threshold


def _assign(root, owners, charge):
    order = [root]
    for node in order:
        order.extend(x for x in node.children if isinstance(x, _Node))
    for key in range(len(order) - 1, 0, -1):
        node = order[key]
        pool = _Pool(sum(isinstance(x, int) for x in node.children))
        for child in node.children:
            if isinstance(child, _Node):
                pool = pool.merge(child.pool)
                child.pool = None
        node.threshold = pool.choose(key, node.depth, charge)
        node.pool = pool

    todo = [(root, root)]
    while todo:
        node, parent = todo.pop()
        head = node if node.threshold > parent.depth else parent
        for child in node.children:
            if isinstance(child, _Node):
                todo.append((child, head))
            else:
                owners[child] = head


def factor(rows, *, min_prefix=64, min_count=2):
    """Group homogeneous str or bytes rows as (head, index_tuple, tail_tuple).

    Each input index occurs exactly once, in ascending order within a group.
    Groups follow their first input occurrence. Unmatched rows share at most
    one empty head. Lengths count Unicode code points for str, bytes otherwise.

    With min_count=2 this maximizes total saved payload under min_prefix.
    For a larger minimum k the exact objective is more conservative, summing
    (group_size - k + 1) * len(head) over groups. Any group of fewer than k
    rows would have nonpositive value and ties skip the new head.

    After sorting, the compact tree and iterative traversal use O(n) auxiliary
    entries and O(total input length + n log² n) work, counting comparisons
    and arithmetic on input-sized indices as constant-time operations.
    """
    for name, value, minimum in (("min_prefix", min_prefix, 1), ("min_count", min_count, 2)):
        if type(value) is not int:
            raise TypeError(f"{name} must be an integer")
        if value < minimum:
            raise ValueError(f"{name} must be at least {minimum}")
    if isinstance(rows, (str, bytes, bytearray)):
        raise TypeError("rows must be an iterable of strings or byte strings")
    data = tuple(rows)
    if not data:
        return []
    kind = type(data[0])
    if kind not in (str, bytes) or any(type(x) is not kind for x in data):
        raise TypeError("all rows must be str or all rows must be bytes")
    root = _Node(0)
    owners = None
    for ids in _blocks(data, min_prefix, min_count):
        if owners is None:
            owners = [root] * len(data)
        first, last = data[ids[0]], data[ids[-1]]
        depth = _common(first, last, min_prefix)
        # The extremes determine the common depth of the entire block. A
        # split or omitted row loses at least depth before any tail savings.
        # Use strict inequality to preserve the usual tie-breaking behavior.
        if (len(ids) == min_count or first == last or
                sum(len(data[i]) - depth for i in ids) < depth):
            node = _Node(depth)
        else:
            node = _tree(data, ids, depth)
            if len(node.children) < len(ids):
                root.children.append(node)
                continue
        for i in ids:
            owners[i] = node

    if owners is None:
        return [(kind(), tuple(range(len(data))), data)]
    if root.children:
        _assign(root, owners, min_count - 1)
    groups = {}
    for index, node in enumerate(owners):
        groups.setdefault(node, []).append(index)
    return [(data[ids[0]][:node.depth], tuple(ids),
             tuple(data[i][node.depth:] for i in ids))
            for node, ids in groups.items()]
