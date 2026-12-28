"""Online editing of byte scripts with a frozen range index and sparse products."""

from functools import lru_cache
from itertools import chain


def _keys_map(ops, first, stop, identity):
    table = bytearray(identity)
    for j in range(stop - 1, first - 1, -1):
        a, b = ops[j]
        table[a], table[b] = table[b], table[a]
    return bytes(table)


def _stock_map(ops, first, stop, identity):
    shift, lo, hi = 0, 0, 255
    for j in range(stop - 1, first - 1, -1):
        shift += ops[j]
        if shift > lo:
            if shift >= hi:
                return bytes([hi]) * 256
            lo = shift
        elif shift + 255 < hi:
            if shift + 255 <= lo:
                return bytes([lo]) * 256
            hi = shift + 255
    return (bytes([lo]) * (lo - shift) + identity[lo:hi+1]
            + bytes([hi]) * (255 + shift - hi))


def _layers_map(ops, first, stop, identity):
    cols = [1 << t for t in range(8)]
    for j in range(stop - 1, first - 1, -1):
        a, b = ops[j]
        cols[a] ^= cols[b]
    # In the upper half of each doubling, also set the next input bit.
    packed = 0
    ones = 1
    width = 8
    for c in cols:
        packed |= (packed ^ (c * ones)) << width
        ones |= ones << width
        width *= 2
    return packed.to_bytes(256, 'little')


def _compiler(kind):
    if kind == 'keys':
        return _keys_map
    if kind == 'stock':
        return _stock_map
    if kind == 'layers':
        return _layers_map
    raise ValueError(kind)


def _index(kind, frozen, identity):
    """Range products over a single immutable version. Only index whole blocks."""
    compile_span = _compiler(kind)
    n = len(frozen)
    width = n.bit_length()
    count = (n + width - 1) // width
    size = 1 << (count - 1).bit_length()
    maps = [identity] * (size * 2)
    for k in range(count):
        start = k * width
        maps[size+k] = compile_span(frozen, start, min(start + width, n), identity)
    for k in range(size - 1, 0, -1):
        maps[k] = maps[2*k].translate(maps[2*k+1])

    def range_map(start, stop):
        if start == stop:
            return identity
        left = (start + width - 1) // width
        right = stop // width
        if left >= right:
            return compile_span(frozen, start, stop, identity)
        a = (identity if start == left * width
             else compile_span(frozen, start, left * width, identity))
        b = (identity if stop == right * width
             else compile_span(frozen, right * width, stop, identity))
        left += size
        right += size
        while left < right:
            if left & 1:
                a = a.translate(maps[left])
                left += 1
            if right & 1:
                right -= 1
                b = maps[right].translate(b)
            left >>= 1
            right >>= 1
        return a.translate(b)

    return range_map


class _Leaf:
    """The command at start is editable. Everything after it is frozen."""
    __slots__ = 'start', 'end', 'cmd', 'tail', 'value', 'parent'
    height = 0

    def __init__(self, start, end, cmd, tail, value):
        self.start, self.end, self.cmd = start, end, cmd
        self.tail, self.value = tail, value
        self.parent = None


class _Fork:
    __slots__ = 'left', 'right', 'start', 'value', 'height', 'parent'

    def __init__(self, left, right):
        self.left, self.right = left, right
        left.parent = right.parent = self
        self.start = left.start
        self.height = max(left.height, right.height) + 1
        self.value = left.value.translate(right.value)
        self.parent = None

    def take(self):
        # Break parent cycles on discarded branches during a split.
        children = self.left, self.right
        self.left = self.right = None
        return children


def _join(a, b):
    """Restore AVL balance after a single leaf split, preserving script order."""
    if a.height > b.height + 1:
        x, y = a.take()
        if x.height >= y.height:
            return _Fork(x, _Fork(y, b))
        u, v = y.take()
        return _Fork(_Fork(x, u), _Fork(v, b))
    if b.height > a.height + 1:
        x, y = b.take()
        if y.height >= x.height:
            return _Fork(_Fork(a, x), y)
        u, v = x.take()
        return _Fork(_Fork(a, u), _Fork(v, y))
    return _Fork(a, b)


def _split(node, i, cmd, leaves, interval, apply):
    if node.height:
        left, right = node.take()
        if i < right.start:
            return _join(_split(left, i, cmd, leaves, interval, apply), right)
        return _join(left, _split(right, i, cmd, leaves, interval, apply))
    # i lies strictly inside this leaf. Preserve the mutable old head.
    left_tail = interval(node.start + 1, i)
    right_tail = interval(i + 1, node.end)
    right = _Leaf(i, node.end, cmd, right_tail, apply(cmd, right_tail))
    leaves[i] = right
    node.end, node.tail = i, left_tail
    node.value = apply(node.cmd, left_tail)
    return _Fork(node, right)


def _sparse(kind, ops, pending, edits, answers, render, identity):
    """Freeze the current script, then split each interval at most once per site."""
    interval = _index(kind, ops, identity)
    if kind == 'keys':
        def apply(cmd, tail):
            a, b = cmd
            out = bytearray(tail)
            out[a], out[b] = out[b], out[a]
            return bytes(out)
    elif kind == 'stock':
        def apply(cmd, tail):
            if cmd > 0:
                return tail[cmd:] + tail[-1:] * cmd
            return tail[:1] * -cmd + tail[:256 + cmd]
    else:
        raw = int.from_bytes(identity, 'little')

        @lru_cache(maxsize=64)
        def toggle(cmd):
            a, b = cmd
            width = 1 << a
            mask = (bytes(width) + bytes([1 << b]) * width) * (128 // width)
            return (raw ^ int.from_bytes(mask, 'little')).to_bytes(256, 'little')

        def apply(cmd, tail):
            return toggle(cmd).translate(tail)

    tail = interval(1, len(ops))
    root = _Leaf(0, len(ops), ops[0], tail, apply(ops[0], tail))
    leaves = {0: root}
    for i, cmd in chain((pending,), edits):
        leaf = leaves.get(i)
        if leaf is None:
            if cmd == ops[i]:
                answers.append(answers[-1])
                continue
            before = root.value
            root = _split(root, i, cmd, leaves, interval, apply)
            answers.append(answers[-1] if root.value == before else render(root.value))
            continue
        if leaf.cmd == cmd:
            answers.append(answers[-1])
            continue
        leaf.cmd = cmd
        node, value = leaf, apply(cmd, leaf.tail)
        while value != node.value:
            node.value = value
            node = node.parent
            if node is None:
                answers.append(render(value))
                break
            value = node.left.value.translate(node.right.value)
        else:
            answers.append(answers[-1])
    # Each parent link is cleared just once, with no cyclic tree left behind.
    for node in leaves.values():
        while node.parent is not None:
            parent = node.parent
            node.parent = None
            node = parent
    return tuple(answers)


def _keys(ops, edits, render, identity):
    p = bytearray(identity)
    for a, b in reversed(ops):
        p[a], p[b] = p[b], p[a]
    answers = [render(p)]
    # Inverse prefix before lo and forward suffix after hi.
    left, right = bytearray(identity), bytearray(identity)
    lo, hi = 0, len(ops) - 1
    budget = len(ops)
    credit = budget.bit_length()
    for i, cmd in edits:
        old = ops[i]
        if old == cmd:
            answers.append(answers[-1])
            continue
        a, b = old
        c, d = cmd
        if 2 * i <= lo + hi:
            if i != lo:
                budget = min(len(ops), budget + credit) - abs(i - lo)
                if budget < 0:
                    return _sparse('keys', ops, (i, cmd), edits, answers, render, identity)
                while lo < i:
                    x, y = ops[lo]
                    left[x], left[y] = left[y], left[x]
                    lo += 1
                while lo > i:
                    lo -= 1
                    x, y = ops[lo]
                    left[x], left[y] = left[y], left[x]
            x, y = left[a], left[b]
            p[x], p[y] = p[y], p[x]
            x, y = left[c], left[d]
            p[x], p[y] = p[y], p[x]
        else:
            if i != hi:
                budget = min(len(ops), budget + credit) - abs(i - hi)
                if budget < 0:
                    return _sparse('keys', ops, (i, cmd), edits, answers, render, identity)
                while hi > i:
                    x, y = ops[hi]
                    right[x], right[y] = right[y], right[x]
                    hi -= 1
                while hi < i:
                    hi += 1
                    x, y = ops[hi]
                    right[x], right[y] = right[y], right[x]
            # Apply the correction on outputs. Compose in reverse order
            # when building a table by exchanging its input columns.
            delta = bytearray(identity)
            x, y = right[c], right[d]
            delta[x], delta[y] = y, x
            x, y = right[a], right[b]
            delta[x], delta[y] = delta[y], delta[x]
            p = p.translate(delta)
        ops[i] = cmd
        answers.append(render(p))
    return tuple(answers)


def _band(identity, low, high):
    return identity[low:low+1]*510 + identity[low:high+1] + identity[high:high+1]*510


def _stock(source, ops, edits, render, identity):
    n = len(ops)
    saved = [None] * n
    shift, low, high = 0, 0, 255
    barrier = 0
    for j in range(n - 1, 0, -1):
        saved[j] = shift, low, high
        shift += ops[j]
        if shift > low:
            low = min(shift, high)
        elif shift + 255 < high:
            high = max(shift + 255, low)
        if low == high:
            barrier = j
            break
    short = len(source) <= 256
    prefix = source if short else identity
    plain = _band(identity, 0, 255)
    if barrier:
        answers = [bytes([low]) * len(source)]
        band = None
    else:
        band = _band(identity, low, high)
        offset = 510 + shift - low
        start = offset + ops[0]
        answers = [render(band[start:start+256])]
    pos = 0
    budget, credit = n, n.bit_length()
    for i, cmd in edits:
        if i < barrier or ops[i] == cmd:
            ops[i] = cmd
            answers.append(answers[-1])
            continue
        if pos != i:
            budget = min(n, budget + credit) - abs(i - pos)
            if budget < 0:
                del saved
                return _sparse('stock', ops, (i, cmd), edits, answers, render, identity)
            old_low, old_high = low, high
            if pos < i:
                while pos < i:
                    saved[pos] = prefix
                    start = 510 + ops[pos]
                    prefix = prefix.translate(plain[start:start+256])
                    pos += 1
                shift, low, high = saved[i]
                barrier = 0
            else:
                while pos > i:
                    saved[pos] = shift, low, high
                    shift += ops[pos]
                    if shift > low:
                        low = min(shift, high)
                    elif shift + 255 < high:
                        high = max(shift + 255, low)
                    pos -= 1
                prefix = saved[i]
            if low != old_low or high != old_high:
                band = _band(identity, low, high)
            offset = 510 + shift - low
        ops[i] = cmd
        if low == high:
            answers.append(answers[-1])
            continue
        start = offset + cmd
        out = prefix.translate(band[start:start+256])
        answers.append(out if short else render(out))
    return tuple(answers)


def _layers(source, ops, edits, render, identity):
    short = len(source) <= 256
    data = source if short else identity
    size = len(data)
    inputs = int.from_bytes(data, 'little')
    ones = int.from_bytes(bytes([1]) * size, 'little')
    planes = [(inputs >> k) & ones for k in range(8)]
    cols = [1 << k for k in range(8)]
    saved = [0] * len(ops)
    for j in range(len(ops) - 1, 0, -1):
        a, b = ops[j]
        saved[j] = cols[a]
        cols[a] ^= cols[b]
    base = 0
    for x, y in zip(planes, cols):
        base ^= x * y
    a, b = ops[0]
    value = base ^ (planes[a] * cols[b])
    out = value.to_bytes(size, 'little')
    answers = [out if short else render(out)]
    pos = 0
    budget = len(ops)
    credit = budget.bit_length()
    for i, cmd in edits:
        if ops[i] == cmd:
            answers.append(answers[-1])
            continue
        if pos != i:
            budget = min(len(ops), budget + credit) - abs(pos - i)
            if budget < 0:
                del saved
                return _sparse('layers', ops, (i, cmd), edits, answers, render, identity)
            while pos < i:
                a, b = ops[pos]
                saved[pos] = planes[b]
                planes[b] ^= planes[a]
                pos += 1
                a, b = ops[pos]
                cols[a] = saved[pos]
            while pos > i:
                a, b = ops[pos]
                saved[pos] = cols[a]
                cols[a] ^= cols[b]
                pos -= 1
                a, b = ops[pos]
                planes[b] = saved[pos]
            base = value ^ (planes[a] * cols[b])
        ops[i] = cmd
        a, b = cmd
        updated = base ^ (planes[a] * cols[b])
        if updated == value:
            answers.append(answers[-1])
            continue
        value = updated
        out = value.to_bytes(size, 'little')
        answers.append(out if short else render(out))
    return tuple(answers)


def improved(payload):
    """Return the initial byte string and one complete snapshot for every edit."""
    kind, source, program, edits = payload
    if not program:
        return (source,)
    if not source:
        return (source,) + tuple(source for _ in edits)
    identity = bytes.maketrans(b'', b'')
    if not edits:
        return (source.translate(_compiler(kind)(program, 0, len(program), identity)),)
    render = source.translate
    if len(source) > len(identity):
        # Repeated versions may share their immutable result even after a jump.
        translate = lru_cache(maxsize=64)(render)

        def render(table):
            return translate(bytes(table))

    if kind == 'keys':
        return _keys(list(program), iter(edits), render, identity)
    if kind == 'stock':
        return _stock(source, list(program), iter(edits), render, identity)
    if kind == 'layers':
        return _layers(source, list(program), iter(edits), render, identity)
    raise ValueError(kind)
