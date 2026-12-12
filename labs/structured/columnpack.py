"""Lossless column storage with direct lookup and exact aggregate queries.

The wire form is [row_count, {field: [operation, ...], ...}]. Each record
must have the same ordered key sequence. Read README.md for the grammar.
"""
from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, chain, cycle, islice, pairwise, repeat
from math import gcd
from operator import eq, sub
import re
import sys

if __package__:
    from .jsonio import dumps, identity
else:
    from jsonio import dumps, identity


_NIBBLES = {format(k, 'x'): tuple(bool(k & (1 << b)) for b in range(4))
            for k in range(16)}


def applicable(value):
    if type(value) is not list:
        return False
    if not value:
        return True
    if type(value[0]) is not dict:
        return False
    keys = tuple(value[0])
    return all(type(row) is dict and tuple(row) == keys for row in value)


def _period(codes):
    """Smallest repeating prefix, allowing a truncated last repetition."""
    border = [0] * len(codes)
    j = 0
    for i in range(1, len(codes)):
        while j and codes[i] != codes[j]:
            j = border[j-1]
        if codes[i] == codes[j]:
            j += 1
        border[i] = j
    return len(codes) - j


def _serial(values):
    """Factor one decimal run inside otherwise identical strings."""
    first, second = values[:2]
    if type(first) is not str or type(second) is not str or first == second:
        return None
    # With a varying consecutive number, the first mismatch falls within
    # that number or immediately after it (9 -> 90).
    k = next((j for j, (a, b) in enumerate(zip(first, second)) if a != b),
             min(len(first), len(second)))
    for m in re.finditer('[0-9]+', first):
        if not m.start() <= k <= m.end() or len(m[0]) > 128:
            continue
        left, right = first[:m.start()], first[m.end():]
        if not second.startswith(left) or not second.endswith(right):
            continue
        end = len(second)-len(right)
        digits = second[len(left):end]
        if not (digits.isascii() and digits.isdigit()) or len(digits) > 128:
            continue
        start = int(m[0])
        step = int(digits)-start
        if not step or start + (len(values)-1)*step < 0:
            continue
        width = min(len(digits), len(m[0]))
        for w in dict.fromkeys((width, 1)):
            if all(type(v) is str and
                   v == left + str(start+i*step).zfill(w) + right
                   for i, v in enumerate(values)):
                return ['s', left, start, step, w, right]
    return None


_DIGITS = bytes.maketrans(bytes(range(10)), b'0123456789')


def _possible_period(seq, size):
    # A representation of p values needs at least 7+2p bytes.
    upper = (size-8)//2
    if upper < 1:
        return None
    if type(seq) is bytes and len(seq) > 8:
        # A winning candidate needs a border of at least n-upper.
        width = max(8, len(seq)-upper)
        pos = seq.find(seq[:width], 1)
        if pos < 0:
            if len(seq)-upper < 8:
                for d in range(7, 0, -1):
                    if seq.startswith(seq[-d:]):
                        return len(seq)-d
                return len(seq)
            return None
        if seq.startswith(seq[pos:]):
            return pos
    return _period(seq)


def _spec(values):
    n, a = len(values), values[0]
    if n == 1:
        return ['=', a]
    kind = type(a)
    if n >= 3 and kind is str:
        encoded = _serial(values)
        if encoded is not None:
            if n >= 10 or len(dumps(encoded)) < len(dumps(['v', *values])):
                return encoded

    # Raw Python equality agrees with typed JSON identity within these
    # homogeneous columns. Float zeros take the general path for their sign.
    plain = (kind in (int, bool, str, float, type(None))
             and list(map(type, values)).count(kind) == n
             and (kind is not float or 0.0 not in values))
    ints = plain and kind is int
    width = None
    if plain:
        if values.count(a) == n:
            return ['=', a]
        if ints and n >= 3:
            step = values[1]-a
            if step and all(map(eq, values, range(a, a+n*step, step))):
                return ['+', a, step]
        counts = Counter(values)
        k = len(counts)
        if k == n and not ints:
            return ['v', *values]
        # Conservative upper bound on bytes per value including the comma.
        if kind is str:
            width = 3 + 6*max(map(len, counts))
        elif ints:
            width = 3 + max(map(int.bit_length, counts))
        # If the first value occurs once, block=1 and there is no proper
        # period. At least k runs add >=2k bytes, removing at most n-k
        # values. A pool larger than n//2+1 also rules out a majority.
        if (k > max(10, n//2+1) and counts[a] == 1
                and width is not None and (n-k)*width <= 2*k):
            k = n  # only v or t can win
        if k < n:
            pool = list(counts)
            freq = list(counts.values())
            lookup = dict(zip(pool, range(k)))
            mapped = map(lookup.__getitem__, values)
            codes = bytes(mapped) if k <= 256 else list(mapped)
    else:
        codes, pool, lookup, freq = [], [], {}, []
        for v in values:
            key = identity(v)
            j = lookup.get(key)
            if j is None:
                j = lookup[key] = len(pool)
                pool.append(v)
                freq.append(0)
            freq[j] += 1
            codes.append(j)
        k = len(pool)
        if k == 1:
            return ['=', a]
        if k == n:
            return ['v', *values]

    def offer(candidate):
        nonlocal best, size
        length = len(dumps(candidate))
        if length < size:
            best, size = candidate, length

    # v and t use at least 5+2n bytes. If d wins strictly against
    # this bound, skip both serializations. Keep ties in original order.
    # For nonconstant bool columns of n>=3, b beats v and d outright.
    if plain and kind is bool:
        bits = int(bytes(reversed(values)).translate(_DIGITS), 2)
        best = ['b', format(bits, 'x')]
        size = len(dumps(best))
    else:
        dsize = n+9+len(dumps(pool)) if k < n and k <= 10 else None
        size = 5+2*n
        if dsize is None or dsize >= size:
            best = ['v', *values]
            size = len(dumps(best))
            if ints:
                # A difference may need more decimal digits than either input.
                try:
                    offer(['t', a, *map(sub, values[1:], values)])
                except ValueError:
                    pass
            if k == n:
                return best
        if dsize is not None and dsize < size:
            best = ['d', pool, bytes(codes).translate(_DIGITS).decode()]
            size = dsize

    common = max(range(k), key=freq.__getitem__)
    if 2*freq[common] > n and 7+4*(n-freq[common]) < size:
        sparse = ['m', pool[common]]
        for i, j in enumerate(codes):
            if j != common:
                sparse.extend((i, values[i]))
        offer(sparse)

    changes = [0] + [i for i, (x, y) in enumerate(pairwise(codes), 1) if x != y]
    runs = len(changes)
    if runs < n and 5+4*runs < size and (width is None or (n-runs)*width > 2*runs):
        run = ['r']
        for i, stop in zip(changes, changes[1:]+[n]):
            run.extend((stop-i, values[i]))
        offer(run)
    if freq[0] == 1:
        return best
    block = changes[1]
    if block != 1:
        for i in islice(changes, 2, None):
            block = gcd(block, i)
            if block == 1:
                break
    for b in ((1,) if block == 1 else (1, block)):
        p = _possible_period(codes[::b], size)
        if p is not None and p < n:
            offer(['p', b, *values[:p*b:b]])
    return best


def encode(rows):
    """Encode JSON records with identical field order. No host type coercions."""
    if not applicable(rows):
        raise ValueError('expected an array of records with the same ordered keys')
    if not rows:
        return [0, {}]
    fields = {k: _spec([r[k] for r in rows]) for k in rows[0]}
    return [len(rows), fields]


def _require(ok):
    if not ok:
        raise ValueError('invalid column data')


def _integer(x):
    return type(x) is int


def _fresh(value):
    """Copy a JSON subtree without adding recursion frames per level."""
    if type(value) not in (list, dict):
        return value
    result = type(value)()
    work = [(value, result)]
    while work:
        old, new = work.pop()
        if type(old) is list:
            for child in old:
                if type(child) in (list, dict):
                    clone = type(child)()
                    work.append((child, clone))
                    new.append(clone)
                else:
                    new.append(child)
        else:
            for key, child in old.items():
                if type(child) in (list, dict):
                    clone = type(child)()
                    work.append((child, clone))
                    new[key] = clone
                else:
                    new[key] = child
    return result


class Column:
    """A validated column. Keep the underlying wire value unchanged."""

    def __init__(self, n, spec):
        _require(type(spec) is list and spec and type(spec[0]) is str)
        self.n, self.spec, self.tag = n, spec, spec[0]
        self._totals = self._integer_literals = None
        k, t = len(spec), self.tag
        if t == 'v':
            _require(k == n+1)
        elif t == '=':
            _require(k == 2)
        elif t == '+':
            _require(k == 3 and all(map(_integer, spec[1:])))
        elif t == 's':
            _require(k == 6 and type(spec[1]) is str and type(spec[5]) is str and
                     all(map(_integer, spec[2:5])) and 1 <= spec[4] <= 128 and
                     spec[2] >= 0 and spec[2]+(n-1)*spec[3] >= 0)
        elif t == 'p':
            _require(k >= 3 and _integer(spec[1]) and 1 <= spec[1] <= n and
                     k-2 <= (n-1)//spec[1]+1)
        elif t == 'r':
            _require(k >= 3 and k % 2 == 1 and
                     all(_integer(c) and c > 0 for c in spec[1::2]))
            self._ends = tuple(accumulate(spec[1::2]))
            _require(self._ends[-1] == n)
        elif t == 'm':
            _require(k >= 2 and k % 2 == 0)
            self._indices = tuple(spec[2::2])
            prev = -1
            for i in self._indices:
                _require(_integer(i) and prev < i < n)
                prev = i
        elif t == 'b':
            _require(k == 2 and type(spec[1]) is str and spec[1] and
                     len(spec[1]) <= (n+3)//4 and set(spec[1]) <= _NIBBLES.keys())
            self._bits = int(spec[1], 16)
            _require(self._bits.bit_length() <= n)
        elif t == 'd':
            _require(k == 3 and type(spec[1]) is list and 1 <= len(spec[1]) <= 10
                     and type(spec[2]) is str and len(spec[2]) == n and
                     set(spec[2]) <= set('0123456789'[:len(spec[1])]))
        elif t == 't':
            _require(k == n+1 and all(map(_integer, spec[1:])))
        else:
            raise ValueError('unknown column operation')

    def _at(self, i):
        t, s = self.tag, self.spec
        if t == 'v':
            return s[i+1]
        if t == '=':
            return s[1]
        if t == '+':
            return s[1]+i*s[2]
        if t == 's':
            return s[1] + str(s[2]+i*s[3]).zfill(s[4]) + s[5]
        if t == 'p':
            return s[2+i//s[1] % (len(s)-2)]
        if t == 'r':
            return s[2+2*bisect_right(self._ends, i)]
        if t == 'm':
            j = bisect_left(self._indices, i)
            if j < len(self._indices) and self._indices[j] == i:
                return s[3+2*j]
            return s[1]
        if t == 'b':
            j, bit = divmod(i, 4)
            return j < len(s[1]) and _NIBBLES[s[1][-1-j]][bit]
        if t == 'd':
            return s[1][ord(s[2][i])-48]
        if self._totals is None:
            self._totals = tuple(accumulate(s[1:]))
        return self._totals[i]

    def __getitem__(self, i):
        if not _integer(i) or not 0 <= i < self.n:
            raise IndexError('row index outside the column')
        return _fresh(self._at(i))

    def _items(self):
        # islice and repeat limit counts to sys.maxsize. A range can be
        # iterated lazily even when its length exceeds that limit.
        if self.n > sys.maxsize:
            return (self._at(i) for i in range(self.n))
        t, s = self.tag, self.spec
        if t == 'v':
            return iter(s[1:])
        if t == '=':
            return repeat(s[1], self.n)
        if t == '+':
            return iter(range(s[1], s[1]+self.n*s[2], s[2])) if s[2] else repeat(s[1], self.n)
        if t == 's':
            _, pre, a, d, width, post = s
            return (pre + str(a+i*d).zfill(width) + post for i in range(self.n))
        if t == 'r':
            return chain.from_iterable(repeat(v, k) for k, v in zip(s[1::2], s[2::2]))
        if t == 't':
            return accumulate(s[1:])
        if t == 'p':
            blocks = cycle(s[2:])
            if s[1] != 1:
                blocks = chain.from_iterable(repeat(v, s[1]) for v in blocks)
            return islice(blocks, self.n)
        if t == 'b':
            flags = chain.from_iterable(map(_NIBBLES.__getitem__, reversed(s[1])))
            return islice(chain(flags, repeat(False)), self.n)
        if t == 'd':
            book = {str(i): x for i, x in enumerate(s[1])}
            return map(book.__getitem__, s[2])
        return self._defaults()

    def _defaults(self):
        pos, s = 0, self.spec
        for i, v in zip(self._indices, s[3::2]):
            yield from repeat(s[1], i-pos)
            yield v
            pos = i+1
        yield from repeat(s[1], self.n-pos)

    def __iter__(self):
        if self.tag in ('+', 's', 't', 'b'):
            return self._items()
        if self.tag != 'v':
            if self.tag == 'd':
                pool = self.spec[1]
            elif self.tag == 'p':
                pool = self.spec[2:]
            elif self.tag == 'r':
                pool = self.spec[2::2]
            else:
                pool = self.spec[1::2]
            if all(type(x) not in (dict, list) for x in pool):
                return self._items()
        return map(_fresh, self._items())

    def _weighted(self):
        """Yield value, frequency pairs. Values can occur in multiple pairs."""
        s, t, n = self.spec, self.tag, self.n
        if t == '=':
            yield s[1], n
        elif t == 'm':
            yield s[1], n-len(self._indices)
            for x in s[3::2]:
                yield x, 1
        elif t == 'r':
            yield from zip(s[2::2], s[1::2])
        elif t == 'p':
            b = s[1]
            whole, rest = divmod(n, b*(len(s)-2))
            for j, v in enumerate(s[2:]):
                yield v, b*whole + min(b, max(0, rest-j*b))
        elif t == 'd':
            for j, v in enumerate(s[1]):
                yield v, s[2].count(str(j))
        else:
            for x in self._items():
                yield x, 1

    def sum_int(self):
        """Sum an all-integer column exactly, with no bool-to-int conversion."""
        s = self.spec
        if self.tag == '+':
            return self.n*s[1]+self.n*(self.n-1)//2*s[2]
        if self.tag == 't':
            return sum(accumulate(s[1:]))
        if self.tag == 'v':
            if self._integer_literals is None:
                self._integer_literals = all(type(x) is int for x in islice(s, 1, None))
            if not self._integer_literals:
                raise TypeError('sum_int requires only integers')
            return sum(s[1:])
        total = 0
        for value, count in self._weighted():
            if count and not _integer(value):
                raise TypeError('sum_int requires only integers')
            if count:
                total += count*value
        return total

    def count(self, value):
        """Count occurrences with exact JSON types, numeric signs and field order."""
        s = self.spec
        if self.tag == '+':
            if not _integer(value):
                return 0
            if not s[2]:
                return self.n if value == s[1] else 0
            i, r = divmod(value-s[1], s[2])
            return int(r == 0 and 0 <= i < self.n)
        if self.tag == 'b':
            if type(value) is not bool:
                return 0
            ones = self._bits.bit_count()
            return ones if value else self.n-ones
        if self.tag == 's':
            _, pre, a, d, _, post = s
            if type(value) is not str or not value.startswith(pre) or not value.endswith(post):
                return 0
            core = value[len(pre):len(value)-len(post)]
            if not (core.isascii() and core.isdigit()):
                return 0
            if not d:
                return self.n if value == self._at(0) else 0
            try:
                i, r = divmod(int(core)-a, d)
            except ValueError:
                return 0
            return int(r == 0 and 0 <= i < self.n and self._at(i) == value)
        target = identity(value)
        if self.tag == 'd':
            return sum(s[2].count(str(j)) for j, v in enumerate(s[1]) if identity(v) == target)
        return sum(k for v, k in self._weighted() if identity(v) == target)


class Table:
    """Indexed view over a column wire, with no expansion of unrelated fields."""

    def __init__(self, wire, *, max_cells=None):
        _require(type(wire) is list and len(wire) == 2)
        n, fields = wire
        _require(_integer(n) and n >= 0 and type(fields) is dict and (n or not fields))
        if max_cells is not None and n*max(1, len(fields)) > max_cells:
            raise ValueError('cell limit exceeded')
        self.n = n
        self._columns = {}
        for name, spec in fields.items():
            _require(type(name) is str)
            self._columns[name] = Column(n, spec)

    @property
    def columns(self):
        return self._columns.keys()

    def __len__(self):
        return self.n

    def __getitem__(self, name):
        return self._columns[name]

    def row(self, i, keys=None):
        if not _integer(i) or not 0 <= i < self.n:
            raise IndexError('row index outside the table')
        names = self.columns if keys is None else keys
        if keys is not None:
            names = tuple(names)
            if len(set(names)) != len(names):
                raise ValueError('duplicate projection key')
        return {key: self[key][i] for key in names}

    def records(self, keys=None):
        """Iterate fresh dictionaries. A projection follows the requested key order."""
        names = tuple(self.columns if keys is None else keys)
        if not names:
            for _ in range(self.n):
                yield {}
            return
        if len(set(names)) != len(names):
            raise ValueError('duplicate projection key')
        for cells in zip(*(self[key] for key in names)):
            yield dict(zip(names, cells))


def decode(wire, *, max_cells=None):
    return list(Table(wire, max_cells=max_cells).records())
