"""Lossless column storage with direct lookup and exact aggregate queries.

The wire form is [row_count, {field: [operation, ...], ...}]. Each record
must have the same ordered key sequence. Read README.md for the grammar.
"""
from bisect import bisect_left, bisect_right
from itertools import accumulate, chain, cycle, islice, repeat
from math import gcd
import re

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


def _spec(values):
    n = len(values)
    a = values[0]
    if n == 1:
        return ['=', a]
    if type(a) in (str, bool, int, type(None)):
        if all(type(x) is type(a) and x == a for x in values):
            return ['=', a]
    ints = type(a) is int and all(type(x) is int for x in values)
    if ints and n >= 3:
        step = values[1] - a
        if all(x == a+i*step for i, x in enumerate(values)):
            return ['+', a, step]
    if n >= 3 and type(a) is str:
        encoded = _serial(values)
        if encoded is not None:
            if n >= 10 or len(dumps(encoded)) < len(dumps(['v', *values])):
                return encoded

    plain = ints or type(a) is str and all(type(x) is str for x in values)
    codes, pool, lookup, freq = [], [], {}, []
    for v in values:
        key = v if plain else identity(v)
        j = lookup.get(key)
        if j is None:
            j = lookup[key] = len(pool)
            pool.append(v)
            freq.append(0)
        freq[j] += 1
        codes.append(j)
    if len(pool) == 1:
        return ['=', a]

    best = ['v', *values]
    if not ints and len(pool) == n:
        return best
    size = len(dumps(best))

    def offer(spec):
        nonlocal best, size
        length = len(dumps(spec))
        if length < size:
            best, size = spec, length

    if ints:
        # Two individually printable integers can differ by one more digit
        # than the interpreter's conversion limit. The literals already fit.
        try:
            offer(['t', a, *(values[i]-values[i-1] for i in range(1, n))])
        except ValueError:
            pass
    if type(a) is bool and all(type(v) is bool for v in values):
        bits = int(''.join('1' if v else '0' for v in reversed(values)), 2)
        offer(['b', format(bits, 'x')])
    if len(pool) == n:
        return best
    if len(pool) <= 10:
        digits = '0123456789'
        offer(['d', pool, ''.join(digits[j] for j in codes)])

    common = max(range(len(pool)), key=freq.__getitem__)
    if freq[common]*2 > n:
        spec = ['m', pool[common]]
        for i, j in enumerate(codes):
            if j != common:
                spec.extend((i, values[i]))
        offer(spec)

    change = [0]
    block = 0
    for i in range(1, n):
        if codes[i] != codes[i-1]:
            change.append(i)
            block = gcd(block, i)
    if len(change) < n:
        run = ['r']
        for i, k in zip(change, change[1:]+[n]):
            run.extend((k-i, values[i]))
        offer(run)
    for b in dict.fromkeys((1, block)):
        period = _period(codes[::b])
        if period < n:
            offer(['p', b, *values[:period*b:b]])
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
