"""A bounded reader for sums over one or two integer coordinates.

The caller has already checked the ASCII alphabet, parameters and length.
Parse by token index, evaluating only the coefficients of each polynomial.
An unsupported form or a conservative size limit returns None.
"""

_LIMIT = 10**15
# Each slot has room for the cube of any parameter. Biasing all the
# slots at once lets us extract even negative coefficients by masking.
_HALF = 1 << 159
_MASK = (1 << 160) - 1
_X = 1 << 640
_Y = 1 << 800
_BIAS = (((1 << 2560) - 1) // _MASK) * _HALF
_SHIFTS = (0, 640, 800, 1280, 1440, 1600, 1920, 2080, 2240, 2400)
_OPS = ('<', '>', '[', ']', '?', '~')
_SIGNS = ('<', '>', '<=', '>=', '==', '!=')


def _tokens(s):
    # Sentinels outside the permitted alphabet retain adjacency. Separate
    # stars cannot become a power, nor may two separated slashes form //.
    s = s.replace('**', ' ^ ').replace('//', ' : ')
    s = s.replace('<=', ' [ ').replace('>=', ' ] ')
    s = s.replace('==', ' ? ').replace('!=', ' ~ ')
    if '/' in s or '=' in s or '!' in s:
        raise ValueError
    s = s.replace('(', ' ( ').replace(')', ' ) ')
    s = s.replace('+', ' + ').replace('-', ' - ').replace('*', ' * ')
    return s.replace('<', ' < ').replace('>', ' > ').split()


def _strip(t, start, middle, end):
    # Unmatched opens before a separator must enclose the whole form.
    # Its two operands must then parse independently up to their limits.
    if t[start] == '(':
        part = t[start:middle]
        count = part.count('(') - part.count(')')
        if count:
            if (count < 0 or t[start:start+count] != ['(']*count
                    or t[end-count:end] != [')']*count):
                raise ValueError
            return start+count, end-count
    return start, end


def _atom(t, i):
    # Right operands of powers and floors must remain single atoms,
    # even when explicitly parenthesized.
    start = i
    while t[i] == '(':
        i += 1
    stop = i + 1 + i-start
    if t[i+1:stop] != [')']*(i-start):
        raise ValueError
    return t[i], stop


def _horner(w):
    p = w[6]
    for k in (w[3], w[1], w[0]):
        if p:
            p = ('*', p, 'x')
            if k:
                p = ('+', p, k)
        else:
            p = k
    return p


def _low(p):
    return ((p + _HALF) & _MASK) - _HALF


class _Reader:
    def __init__(self, tokens, params, grid):
        self.t = tokens
        self.params = params
        self.grid = grid
        self.used = {'n', 'h'} if grid else {'n'}
        self.lines = []

    def number(self, word):
        if word[0].isdigit():
            if len(word) > 16 or not word.isdecimal() or (len(word) > 1 and word[0] == '0'):
                raise ValueError
            v = int(word)
            if v > _LIMIT:
                raise ValueError
            return v
        v = self.params[word]
        self.used.add(word)
        return v

    # Substitute x = B^4, y = B^5 for B = 2^160. Monomials of total
    # degree k occupy slots 4k through 5k, disjoint for k <= 3. A product
    # of larger degree has a unique leading slot at index >= 16. Its
    # leading term cannot disappear because the sum of absolute values
    # stays below 2^158. This bound also leaves room for test subtraction.
    def expr(self, i, precedence=0):
        # Return the next index, packed value, coefficient bound, tree
        # depth and whether the root is a floor. Grouping preserves the
        # last flag but a unary sign on the entire floor clears it.
        t = self.t
        before = len(self.lines)
        start = i
        negative = False
        while t[i] in ('+', '-'):
            negative ^= t[i] == '-'
            i += 1
        signs = i-start
        word = t[i]
        i += 1
        depth = 1
        root = False
        if word == '(':
            i, p, size, depth, root = self.expr(i)
            if t[i] != ')':
                raise ValueError
            i += 1
        elif word == 'x':
            p, size = _X, 1
        elif word == 'y' and self.grid:
            p, size = _Y, 1
        else:
            p = self.number(word)
            size = abs(p)

        # The power binds more tightly than a leading sign. Only a
        # single literal exponent is admitted at this level.
        if t[i] == '^':
            power = t[i+1]
            i += 2
            if power == '(':
                power, i = _atom(t, i-1)
            if power == '2':
                p, size = p*p, size*size
            elif power == '3':
                p, size = p*p*p, size*size*size
            else:
                raise ValueError
            depth += 1
            root = False
        if signs:
            if negative:
                p = -p
            depth += signs
            root = False

        while True:
            if depth > 32 or size.bit_length() > 158 or p.bit_length() > 2559:
                raise ValueError
            op = t[i]
            if op == ':' and precedence < 2:
                # Everything to the left within this product belongs
                # to the numerator. No floor can occur inside it.
                if self.grid or len(self.lines) != before:
                    raise ValueError
                word = t[i+1]
                i += 2
                if word == '(':
                    word, i = _atom(t, i-1)
                den = self.number(word)
                offset = _low(p)
                slope = (p-offset) >> 640
                if den <= 0 or abs(slope) > _LIMIT or abs(offset) > _LIMIT:
                    raise ValueError
                self.lines.append((slope, offset, den))
                p, size, root = _Y, 1, True
                depth += 1
                continue
            if op == '*' and precedence < 2:
                i, q, bound, level, _ = self.expr(i+1, 2)
                p *= q
                size *= bound
            elif not precedence and op in ('+', '-'):
                i, q, bound, level, _ = self.expr(i+1, 1)
                p = p+q if op == '+' else p-q
                size += bound
            else:
                return i, p, size, depth, root
            depth = 1 + max(depth, level)
            root = False

    def value(self, start, end):
        i, p, _, _, root = self.expr(start)
        if i != end:
            raise ValueError
        return p, root

    def weights(self, start, end):
        packed = self.value(start, end)[0] + _BIAS
        w = tuple(((packed >> pos) & _MASK) - _HALF for pos in _SHIFTS)
        if max(map(abs, w)) > 10**6:
            raise ValueError
        return w

    def compare(self, start, end):
        j = start
        while j < end and self.t[j] not in _OPS:
            j += 1
        if j == end:
            raise ValueError
        start, end = _strip(self.t, start, j, end)
        left, lf = self.value(start, j)
        right, rf = self.value(j+1, end)
        return _SIGNS[_OPS.index(self.t[j])], left-right, lf, rf

    def bounds(self, start, end):
        rules = []
        t = self.t
        if t[start] == '(' and 'and' in t[start:end]:
            start, end = _strip(t, start, t.index('and', start, end), end)
        while True:
            try:
                stop = t.index('and', start, end)
            except ValueError:
                stop = end
            op, p, _, _ = self.compare(start, stop)
            b = _low(p)
            rest = (p-b) >> 640
            u = _low(rest)
            v = (rest-u) >> 160
            # Any higher monomial would force v outside this bound.
            if abs(u) > _LIMIT or abs(v) > _LIMIT or op == '!=':
                raise ValueError
            if op in ('<', '<=', '=='):
                rules.append((u, v, -b-int(op == '<')))
            if op in ('>', '>=', '=='):
                rules.append((-u, -v, b-int(op == '>')))
            if len(rules) > 48 or abs(rules[-1][2]) > 10**30:
                raise ValueError
            if stop == end:
                return tuple(rules)
            start = stop+1


def _request(t, params):
    # Each arithmetic node consumes at least one non-parenthesis
    # token. Large, heavily grouped grids get a separate nesting bound.
    if len(t) > 320:
        opens = t.count('(')
        if opens > 190 or len(t)-opens-t.count(')') > 320:
            return None
    if t[:2] != ['sum', '('] or t[-1] != ')' or params['n'] < 0:
        return None
    loop = t.index('for')
    if t[loop:loop+7] != ['for', 'x', 'in', 'range', '(', 'n', ')']:
        return None
    start, end = _strip(t, 2, loop, len(t)-1)
    i = loop+7
    grid = t[i] == 'for'
    if grid:
        if t[i:i+7] != ['for', 'y', 'in', 'range', '(', 'h', ')'] or params['h'] < 0:
            return None
        i += 7
    reader = _Reader(t, params, grid)
    n = params['n']
    alternative = (0,)*10
    test = None
    if 'if' in t[start:loop]:
        if grid or i != end:
            return None
        branch = t.index('if', start, loop)
        other = t.index('else', branch, loop)
        start, stop = _strip(t, start, branch, loop)
        test = branch+1, other
        weights = reader.weights(start, branch)
        alternative = reader.weights(other+1, stop)
    else:
        if i != end:
            if i >= end or t[i] != 'if':
                return None
            test = i+1, end
        weights = reader.weights(start, loop)
    line = reader.lines[0] if reader.lines else None
    if line and reader.lines.count(line) != len(reader.lines):
        return None

    if grid:
        rules = reader.bounds(*test) if test else ()
        result = 'grid', (n, params['h'], rules, weights)
    elif not test:
        result = 'rounded', (n, *(line or (0, 0, 1)), weights)
    else:
        reader.lines.clear()
        op, p, lf, rf = reader.compare(*test)
        if lf and rf:
            first, second = reader.lines
            if line and first != line:
                return None
            result = 'paired', (n, first, op, second, weights, alternative)
        else:
            if line or reader.lines:
                return None
            b = _low(p)
            rest = (p-b) >> 640
            u = _low(rest)
            q = (rest-u) >> 640
            if max(abs(q), abs(u), abs(b)) > 10**30:
                return None
            tree = ('if', op, q, u, b, _horner(weights), _horner(alternative))
            result = 'rate', (n, tree)
    return result if len(reader.used) == len(params) else None


def read(source, params):
    try:
        return _request(_tokens(source), params)
    except (ValueError, IndexError, KeyError, RecursionError):
        return None
