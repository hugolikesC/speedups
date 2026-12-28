"""Grow ordered group prefixes on demand and promote discovery by work done."""

from bisect import bisect_left, insort
from struct import Struct, error


class _Group:
    __slots__ = ("pos", "end", "last")

    def __init__(self, end=0):
        self.pos = []
        self.end = end
        self.last = None


def _column(keys):
    """Skip low bytes that are constant across a small sample."""
    first = keys[0]
    different = 0
    n = len(keys)
    for i in range(n - 1, 0, -max(1, n // 16)):
        different |= first ^ keys[i]
        if different & 255:
            break
    byte = ((different & -different).bit_length() - 1) // 8 if different else 0
    shift = 8 * byte
    if byte < 8:
        try:
            packed = Struct("<%dq" % n).pack(*keys)
            return bytearray(packed[byte::8]), shift
        except (error, OverflowError):
            pass
    return bytearray((key >> shift) & 255 for key in keys), shift


class _Index:
    def __init__(self, initial, exhaustive):
        self.keys = initial if type(initial) in (tuple, list) else tuple(initial)
        self.owned = False
        self.groups = {}
        self.full = False
        self.tags = None
        # A query requiring every match can use the filter on its first scan.
        self.credit = 0 if exhaustive else 3 * len(self.keys)

    def edit(self, i, new):
        keys = self.keys
        old = keys[i]
        if old == new:
            return
        if i < 0:
            i += len(keys)
        if not self.owned:
            keys = self.keys = list(keys)
            self.owned = True
        keys[i] = new
        if self.tags is not None:
            self.tags[i] = (new >> self.shift) & 255

        groups = self.groups
        src = groups.get(old)
        if src is not None and i < src.end:
            src.pos.pop(bisect_left(src.pos, i))
            if src.last is not None and i < src.last[2]:
                src.last = None
            if self.full and not src.pos:
                del groups[old]
        dst = groups.get(new)
        if dst is None and self.full:
            dst = groups[new] = _Group(len(keys))
        if dst is not None and i < dst.end:
            insort(dst.pos, i)
            if dst.last is not None and i < dst.last[2]:
                dst.last = None

    def _complete(self):
        """Finish all uncovered suffixes together, retaining prefix replies."""
        groups = self.groups
        self.tags = None
        for i, key in enumerate(self.keys):
            group = groups.get(key)
            if group is None:
                group = groups[key] = _Group()
            if i >= group.end:
                group.pos.append(i)
        n = len(self.keys)
        for group in groups.values():
            group.end = n
        self.full = True

    def stream(self, group, target):
        """Only execute the search below if the consumer exhausts the prefix."""
        pos = group.pos
        yield from pos
        keys = self.keys
        n = len(keys)
        start = group.end
        if start == n:
            return
        if self.credit <= 0:
            if self.tags is None:
                self.tags, self.shift = _column(keys)
                self.credit = 256 * n
            else:
                old_size = len(pos)
                self._complete()
                for j in range(old_size, len(pos)):
                    yield pos[j]
                return

        if self.tags is not None:
            find = self.tags.find
            tag = (target >> self.shift) & 255
            misses = 0
            limit = max(24, n // 64)
            while True:
                i = find(tag, start)
                if i < 0:
                    self.credit -= n - group.end
                    group.end = n
                    return
                start = i + 1
                if keys[i] == target:
                    pos.append(i)
                    self.credit -= start - group.end
                    group.end = start
                    yield i
                else:
                    self.credit -= 128
                    misses += 1
                    if misses >= limit:
                        # Resume direct equality search after this false hit.
                        self.credit -= start - group.end
                        group.end = start
                        break

        index = keys.index
        # A collision-heavy column makes full indexing attractive sooner.
        price = 1 if self.tags is None else 32
        while True:
            try:
                i = index(target, start)
            except ValueError:
                self.credit -= price * (n - group.end)
                group.end = n
                return
            pos.append(i)
            start = i + 1
            self.credit -= price * (start - group.end)
            group.end = start
            yield i


def _answer(kind, rows, positions, arg, n):
    """Return the reply and the exclusive boundary of its dependencies."""
    if kind == "notify":
        return tuple([rows[i][0] for i in positions if rows[i][1] & arg]), n
    if kind == "fill":
        picks = []
        for i in positions:
            lot, amount = rows[i]
            if amount >= arg:
                picks.append((lot, arg))
                return (tuple(picks), 0), i + 1
            picks.append((lot, amount))
            arg -= amount
        return (tuple(picks), arg), n
    if kind == "dispatch":
        x, y = arg
        best = None
        for i in positions:
            vehicle, u, v = rows[i]
            cost = abs(x - u) + abs(y - v)
            if best is None or cost < best[0]:
                best = cost, vehicle
                if not cost:
                    return best, i + 1
        return best, n
    raise ValueError(kind)


def improved(payload):
    kind, initial, rows, requests = payload
    index = _Index(initial, kind == "notify")
    groups = index.groups
    n = len(index.keys)
    out = []
    for edits, target, arg in requests:
        for i, new in edits:
            index.edit(i, new)
        if kind == "notify" and arg == 0:
            out.append(())
            continue
        if kind == "dispatch" and type(arg) is not tuple:
            arg = tuple(arg)

        group = groups.get(target)
        if group is None:
            group = groups[target] = _Group(n if index.full else 0)
        elif (group.last is not None and type(group.last[0]) is type(arg)
              and group.last[0] == arg):
            out.append(group.last[1])
            continue
        positions = group.pos if group.end == n else index.stream(group, target)
        answer, boundary = _answer(kind, rows, positions, arg, n)
        group.last = arg, answer, boundary
        out.append(answer)
    return tuple(out)
