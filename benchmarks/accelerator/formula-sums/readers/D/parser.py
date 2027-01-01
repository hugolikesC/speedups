"""Read bounded sums by reducing arithmetic during a precedence scan.

The caller has checked the source alphabet and the parameter dictionary.
Each monomial x**i * y**j has key 4*(i+j)+j. Keys add under multiplication,
and any sum >= 16 would exceed degree three. Dropping zero coefficients
after every operation lets subsequent products use the effective degree.

Parenthesis links delimit charges and comparisons. Decline more than
320 tokens or a number running into a following name or keyword.
"""

_MAX = 10**15
_WIDE = 10**60
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)


def _scan(s):
    # Each counted arithmetic node needs at least one token. This cap
    # also keeps the parenthesis depth below Python's syntax limit.
    t, opens, closes = [], [], {}
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        i += 1
        if c == ' ':
            continue
        if c.isalpha():
            j = i-1
            while i < n and (s[i].isalnum() or s[i] == '_'):
                i += 1
            c = s[j:i]
        elif c.isdigit():
            j = i-1
            while i < n and s[i].isdigit():
                i += 1
            if i-j > 16 or (i-j > 1 and c == '0') or (i < n and s[i].isalpha()):
                raise ValueError
            c = int(s[j:i])
            if c > _MAX:
                raise ValueError
        elif c == '(':
            opens.append(len(t))
        elif c == ')':
            closes[opens.pop()] = len(t)
        elif c not in '+-':
            if s[i-1:i+1] in ('**', '//', '<=', '>=', '==', '!='):
                c = s[i-1:i+1]
                i += 1
            elif c not in '*<>':
                raise ValueError
        t.append(c)
    if opens or len(t) > 320:
        raise ValueError
    return t, closes


def _add(p, q, sign):
    for k, v in q.items():
        v = p.get(k, 0) + sign*v
        if abs(v) > _WIDE:
            raise ValueError
        if v:
            p[k] = v
        else:
            del p[k]
    return p


def _mul(p, q):
    if not p or not q:
        return {}
    out = {}
    for i, a in p.items():
        for j, b in q.items():
            k = i+j
            if k >= 16:
                raise ValueError
            v = out.get(k, 0) + a*b
            if abs(v) > _WIDE:
                raise ValueError
            if v:
                out[k] = v
            else:
                del out[k]
    return out


def _horner(c):
    value = c[6]
    for i in (3, 1, 0):
        if value:
            value = ('*', value, 'x')
            if c[i]:
                value = ('+', value, c[i])
        else:
            value = c[i]
    return value


class _Reader:
    __slots__ = ('t', 'closes', 'params', 'used', 'grid', 'line')

    def peel(self, lo, hi):
        while self.closes.get(lo) == hi-1:
            lo += 1
            hi -= 1
        if lo >= hi:
            raise ValueError
        return lo, hi

    def number(self, token):
        if type(token) is int:
            return token
        value = self.params[token]
        self.used.add(token)
        return value

    def expr(self, i, level=1):
        # Level 1 accepts sums, 2 starts at products and 3 starts at
        # signs and powers. A leading sign consumes the power to its
        # right before applying its own effect. Track tree height
        # explicitly because a long left-associated chain parses flat.
        # kind distinguishes no floor, a bare floor and a larger
        # expression containing a floor, even after a cancellation.
        t = self.t
        item = t[i]
        i += 1
        height, kind = 1, 0
        if item == '(':
            p, i, height, kind = self.expr(i)
            if t[i] != ')':
                raise ValueError
            i += 1
        elif item in ('+', '-'):
            p, i, h, inner = self.expr(i, 3)
            height = h+1
            if inner:
                kind = -1
            if item == '-':
                for k in p:
                    p[k] = -p[k]
        elif item == 'x':
            p = {4: 1}
        elif item == 'y' and self.grid:
            p = {5: 1}
        else:
            value = self.number(item)
            p = {0: value} if value else {}
        while True:
            op = t[i]
            if op == '**' or (op == '//' and level <= 2):
                # The right operand must be one leaf. A following
                # power would bind inside that operand, so decline it.
                i += 1
                if t[i] == '(':
                    end = self.closes[i]+1
                    lo, hi = self.peel(i, end)
                    if hi-lo != 1:
                        raise ValueError
                    leaf = t[lo]
                else:
                    leaf, end = t[i], i+1
                if t[end] == '**':
                    raise ValueError
                if op == '**':
                    if leaf not in (2, 3):
                        raise ValueError
                    sq = _mul(p, p)
                    p = sq if leaf == 2 else _mul(sq, p)
                    if kind:
                        kind = -1
                else:
                    d = self.number(leaf)
                    if self.grid or kind or d <= 0 or max(p, default=0) > 4:
                        raise ValueError
                    a, b = p.get(4, 0), p.get(0, 0)
                    line = a, b, d
                    if abs(a) > _MAX or abs(b) > _MAX or (self.line and line != self.line):
                        raise ValueError
                    self.line = line
                    p, kind = {5: 1}, 1
                i = end
                height += 1
            elif (level == 1 and op in ('+', '-')) or (level <= 2 and op == '*'):
                q, i, h, sub = self.expr(i+1, 3 if op == '*' else 2)
                p = _mul(p, q) if op == '*' else _add(p, q, 1 if op == '+' else -1)
                height = max(height, h)+1
                if kind or sub:
                    kind = -1
            else:
                if height > 32:
                    raise ValueError
                return p, i, height, kind

    def weights(self, lo, hi):
        p, end, _, _ = self.expr(lo)
        if end != hi or any(abs(v) > 10**6 for v in p.values()):
            raise ValueError
        return tuple(p.get(k, 0) for k in _ORDER)

    def compare(self, lo, hi):
        lo, hi = self.peel(lo, hi)
        self.line = None
        p, i, _, first = self.expr(lo)
        op = self.t[i]
        if op not in ('<', '<=', '>', '>=', '==', '!='):
            raise ValueError
        left, self.line = self.line, None
        q, end, _, second = self.expr(i+1)
        if end != hi or first != second or first < 0:
            raise ValueError
        if first:
            return op, left, self.line
        return op, None, _add(p, q, -1)

    def constraints(self, lo, hi, rules, depth=0):
        if depth > 24:
            raise ValueError
        lo, hi = self.peel(lo, hi)
        i = start = lo
        while i < hi:
            token = self.t[i]
            if token == 'and':
                self.constraints(start, i, rules, depth+1)
                start = i+1
            i = self.closes[i]+1 if token == '(' else i+1
        if lo != start:
            self.constraints(start, hi, rules, depth+1)
            return
        op, _, p = self.compare(lo, hi)
        if op == '!=' or max(p, default=0) > 5:
            raise ValueError
        u, v, w = p.get(4, 0), p.get(5, 0), -p.get(0, 0)
        if op in ('<', '<=', '=='):
            rules.append((u, v, w-(op == '<')))
        if op in ('>', '>=', '=='):
            rules.append((-u, -v, -w-(op == '>')))
        if len(rules) > 48 or abs(u) > _MAX or abs(v) > _MAX or abs(rules[-1][2]) > 10**30:
            raise ValueError

    def loop(self, j, axis, size):
        # The ordinary seven-token generator header needs no traversal.
        t = self.t
        if t[j:j+7] == ['for', axis, 'in', 'range', '(', size, ')']:
            return j+7
        # Also allow redundant parentheses around one variable, the
        # range call, or its argument. Reject extra expressions inside.
        i = j+1
        stop = self.closes[i]+1 if t[i] == '(' else i+1
        a, b = self.peel(i, stop)
        if b != a+1 or t[a] != axis or t[stop] != 'in':
            raise ValueError
        i = stop+1
        end = self.closes[i]+1 if t[i] == '(' else self.closes[i+1]+1
        a, b = self.peel(i, end)
        if t[a] != 'range' or self.closes.get(a+1) != b-1:
            raise ValueError
        a, b = self.peel(a+2, b-1)
        if b != a+1 or t[a] != size:
            raise ValueError
        return end

    def parse(self, s, params):
        self.params = params
        self.t, self.closes = _scan(s)
        t = self.t
        lo, hi = self.peel(0, len(t))
        if t[lo] != 'sum' or self.closes.get(lo+1) != hi-1:
            raise ValueError
        lo, hi = self.peel(lo+2, hi-1)
        j = t.index('for', lo, hi)
        i = self.loop(j, 'x', 'n')
        n = params['n']
        if n < 0:
            raise ValueError
        self.used = {'n'}
        self.grid = t[i] == 'for'
        if self.grid:
            i = self.loop(i, 'y', 'h')
            if params['h'] < 0:
                raise ValueError
            self.used.add('h')
        self.line = None
        no = (0,)*10
        if 'if' in t[lo:j]:
            if self.grid or i != hi:
                raise ValueError
            lo, j = self.peel(lo, j)
            a = t.index('if', lo, j)
            b = t.index('else', a+1, j)
            yes, no = self.weights(lo, a), self.weights(b+1, j)
            cond = a+1, b
        else:
            yes = self.weights(lo, j)
            if i != hi and t[i] != 'if':
                raise ValueError
            cond = (i+1, hi) if i != hi else None
        line = self.line
        if self.grid:
            rules = []
            if cond:
                self.constraints(*cond, rules)
            out = 'grid', (n, params['h'], tuple(rules), yes)
        elif not cond:
            out = 'rounded', (n, *(line or (0, 0, 1)), yes)
        else:
            op, left, p = self.compare(*cond)
            if left:
                if line and left != line:
                    raise ValueError
                out = 'paired', (n, left, op, p, yes, no)
            else:
                if line or max(p, default=0) > 8 or any(abs(v) > 10**30 for v in p.values()):
                    raise ValueError
                out = 'rate', (n, ('if', op, p.get(8, 0), p.get(4, 0), p.get(0, 0),
                                  _horner(yes), _horner(no)))
        if len(self.used) != len(params):
            raise ValueError
        return out


def read(source, params):
    """Return a translated request or decline the formula."""
    try:
        return _Reader().parse(source, params)
    except (KeyError, ValueError, TypeError, IndexError, RecursionError, OverflowError):
        return None
