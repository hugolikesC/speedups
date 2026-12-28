"""Incremental ordered reduction of unannotated bytes snapshots."""

_TARGET = 1024
_MIN = _TARGET // 2


def _record(runs, a, b, p, q):
    # Old block indices [a,b) matched the new byte interval [p,q).
    if a == b:
        return
    if runs and runs[-1][1] == a and runs[-1][3] == p:
        a, _, p, _ = runs.pop()
    runs.append((a, b, p, q))


def _match(old, a, b, data, p, q, runs, credit):
    """Partition around exact anchors, spending shared search credit."""
    first, start = a, p
    while a < b:
        block = old[a][0]
        if not data.startswith(block, p, q):
            break
        p += len(block)
        a += 1
    _record(runs, first, a, start, p)

    last, end = b, q
    while a < b:
        block = old[b - 1][0]
        if not data.endswith(block, p, q):
            break
        q -= len(block)
        b -= 1

    width = q - p
    if a < b and width >= _MIN and credit >= width:
        # A central pivot keeps both recursive calls small in old blocks.
        mid = (a + b) // 2
        pivots = ((mid, (a + mid) // 2, (mid + b) // 2)
                  if b - a >= 3 else range(a, b))
        for k in pivots:
            block = old[k][0]
            if len(block) > width:
                continue
            # The only possible placement already failed an edge check.
            if len(block) == width and (k == a or k == b - 1):
                continue
            if credit < width:
                break
            credit -= width
            at = data.find(block, p, q)
            if at >= 0:
                after = at + len(block)
                credit = _match(old, a, k, data, p, at, runs, credit)
                _record(runs, k, k + 1, at, after)
                credit = _match(old, k + 1, b, data, after, q, runs, credit)
                break
    _record(runs, b, last, q, end)
    return credit


def _fill(out, data, p, q, scan):
    if p == q:
        return
    size = q - p
    # Every nonempty gap now spans at least half a target block.
    count = (size + _MIN) // _TARGET
    start = p
    for i in range(1, count + 1):
        end = p + size * i // count
        block = data[start:end]
        out.append((block, scan(block)))
        start = end


def _splice(old, runs, data, scan):
    """Retile gaps, absorbing one neighbor if a gap is too short."""
    blocks = []
    guide = [None] * len(old) if runs else None
    cursor = 0
    for a, b, p, q in runs:
        if 0 < p - cursor < _MIN:
            p += len(old[a][0])
            a += 1
        if a < b and 0 < len(data) - q < _MIN:
            b -= 1
            q -= len(old[b][0])
        if a == b:
            continue
        _fill(blocks, data, cursor, p, scan)
        # Share one run descriptor across all retained old indices.
        guide[a:b] = [(b, len(blocks) - a)] * (b - a)
        blocks.extend(old[a:b])
        cursor = q
    _fill(blocks, data, cursor, len(data), scan)
    return blocks, guide


def _tree(blocks, lo, hi, merge, node=None, base=0, guide=None):
    """Tree nodes hold (block count, summary[, left, right])."""
    size = hi - lo
    if size == 1:
        return (1, blocks[lo][1])

    if node is not None and node[0] > 1:
        run = guide[base]
        if (run and node[0] == size and base + size <= run[0]
                and base + run[1] == lo):
            return node
        # Follow an old split through an insertion or deletion if balanced.
        cut = base + node[2][0]
        run = guide[cut] or guide[cut - 1]
        mid = cut + run[1] if run else lo + size // 2
        if 3 * min(mid - lo, hi - mid) >= size:
            left = _tree(blocks, lo, mid, merge, node[2], base, guide)
            right = _tree(blocks, mid, hi, merge, node[3], cut, guide)
            return (size, merge(left[1], right[1]), left, right)

    mid = lo + size // 2
    left = _tree(blocks, lo, mid, merge)
    right = _tree(blocks, mid, hi, merge)
    return (size, merge(left[1], right[1]), left, right)


class _Engine:
    __slots__ = ("scan", "merge", "data", "blocks", "root", "answer")

    def __init__(self, scan, merge):
        self.scan = scan
        self.merge = merge
        self.data = None
        self.blocks = []
        self.root = None
        self.answer = None

    def apply(self, data):
        if data == self.data:
            return self.answer

        if len(data) < _MIN:
            answer = self.scan(data)
            blocks, root = [], None
        else:
            runs = []
            old = self.blocks
            if old:
                _match(old, 0, len(old), data, 0, len(data), runs, 4 * len(data))
            blocks, guide = _splice(old, runs, data, self.scan)
            root = _tree(blocks, 0, len(blocks), self.merge,
                         self.root if guide else None, 0, guide)
            answer = root[1]

        self.data = data
        self.blocks = blocks
        self.root = root
        self.answer = answer
        return answer


def make(scan, merge):
    """Return an independent engine with apply(data) for plain bytes."""
    return _Engine(scan, merge)
