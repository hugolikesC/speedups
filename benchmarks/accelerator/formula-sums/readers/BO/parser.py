"""Read small sum expressions directly into bounded coefficient tuples.

Use four slots for ordinary rates. Only a grid coordinate or rounded line
needs the full ten slots. Parentheses are handled during precedence parsing.
There is no expression tree to visit twice, and only rate outputs need a
Horner tree. Decline unusual syntax and long arithmetic chains.
"""

_LIMIT = 10**15
_BIG = 10**60
_X = (0, 1, 0, 0)
_Y = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)
_ZERO = (0, 0, 0, 0)


def _wide(p):
    if len(p) == 4:
        return p[0], p[1], 0, p[2], 0, 0, p[3], 0, 0, 0
    return p


def _bound(p):
    if max(p) > _BIG or min(p) < -_BIG:
        raise ValueError
    return p


def _plus(p, q, sign):
    if len(p) == len(q) == 4:
        a, b, c, d = p
        e, f, g, h = q
        if sign == 1:
            return _bound((a+e, b+f, c+g, d+h))
        return _bound((a-e, b-f, c-g, d-h))
    a,b,c,d,e,f,g,h,i,j = _wide(p)
    k,l,m,o,r,s,t,u,v,w = _wide(q)
    if sign == 1:
        return _bound((a+k,b+l,c+m,d+o,e+r,f+s,g+t,h+u,i+v,j+w))
    return _bound((a-k,b-l,c-m,d-o,e-r,f-s,g-t,h-u,i-v,j-w))


def _times(p, q):
    if len(p) == len(q) == 4:
        a, b, c, d = p
        e, f, g, h = q
        if not (b or c or d):
            return _bound((a*e, a*f, a*g, a*h))
        if not (f or g or h):
            return _bound((a*e, b*e, c*e, d*e))
        if (d and (f or g or h)) or (h and (b or c)) or (c and g):
            raise ValueError
        return _bound((a*e, a*f+b*e, a*g+b*f+c*e, a*h+b*g+c*f+d*e))
    a,b,c,d,e,f,g,h,i,j = _wide(p)
    k,l,m,o,r,s,t,u,v,w = _wide(q)
    # A product of two nonzero leading forms has their combined degree.
    if ((g or h or i or j) and any(q[1:]) or
            (t or u or v or w) and any(p[1:]) or
            (d or e or f) and (o or r or s)):
        raise ValueError
    return _bound((a*k, b*k+a*l, c*k+a*m, d*k+b*l+a*o,
                   e*k+c*l+b*m+a*r, f*k+c*m+a*s, g*k+d*l+b*o+a*t,
                   h*k+d*m+e*l+b*r+c*o+a*u, i*k+e*m+f*l+b*s+c*r+a*v,
                   j*k+f*m+c*s+a*w))


def _horner(p):
    acc = p[3]
    for value in (p[2], p[1], p[0]):
        if acc:
            acc = ('*', acc, 'x')
            if value:
                acc = ('+', acc, value)
        else:
            acc = value
    return acc


def read(source, params):
    """Return an exact request or None under the caller's lexical checks."""
    try:
        return _read(source, params)
    except (ValueError, KeyError, IndexError, RecursionError, OverflowError, TypeError):
        return None


def _read(source, params):
    # These four punctuation marks cannot occur in the source alphabet.
    # Protect adjacent two-character operators before separating singles.
    # Adjacent letters and digits stay together, so 2x is never 2 * x.
    if '^' in source or ':' in source or '[' in source or ']' in source:
        return None
    t = (source.replace('**',' ^ ').replace('//',' : ')
         .replace('<=',' [ ').replace('>=',' ] ').replace('==',' == ')
         .replace('!=',' != ').replace('<',' < ').replace('>',' > ')
         .replace('(',' ( ').replace(')',' ) ').replace('+',' + ')
         .replace('-',' - ').replace('*',' * ').split())
    # Each arithmetic node needs a separate token. This also keeps the
    # possible parenthesis nesting below the Python reader's nesting limit.
    if len(t) > 320 or t[:2] != ['sum','('] or t[-1] != ')':
        return None
    n = params['n']
    if n < 0 or not params.keys() <= set(t):
        return None
    loop = t.index('for', 2)
    if t[loop:loop+7] != ['for','x','in','range','(','n',')']:
        return None
    tail = loop+7
    grid = t[tail] == 'for'
    if grid:
        if t[tail:tail+7] != ['for','y','in','range','(','h',')'] or params['h'] < 0:
            return None
        tail += 7

    def unwrap(l, r):
        # Remove only parentheses enclosing the *whole* clause.
        while l < r and t[l] == '(' and t[r-1] == ')':
            level = 1
            for j in range(l+1, r-1):
                if t[j] == '(':
                    level += 1
                elif t[j] == ')':
                    level -= 1
                    if not level:
                        return l, r
            if level != 1:
                raise ValueError
            l, r = l+1, r-1
        return l, r

    yes = (2, loop)
    no = test = None
    if t[tail] == 'if':
        test = (tail+1, len(t)-1)
    elif tail != len(t)-1:
        return None
    if 'if' in t[2:loop]:
        if grid or test:
            return None
        l, r = unwrap(2, loop)
        j = t.index('if', l, r)
        k = t.index('else', j+1, r)
        yes, test, no = (l, j), (j+1, k), (k+1, r)

    def number(s):
        if not s[0].isdigit():
            return params[s]
        if len(s) > 16 or len(s) > 1 and s[0] == '0' or not s.isdecimal():
            raise ValueError
        value = int(s)
        if value > _LIMIT:
            raise ValueError
        return value

    def line(p, token):
        d = number(token)
        if (d <= 0 or len(p) != 4 or p[2] or p[3] or
                abs(p[0]) > _LIMIT or abs(p[1]) > _LIMIT):
            raise ValueError
        return p[1], p[0], d

    pos = end = floors = 0
    active = None
    rounded = False

    def atom(i):
        # Only a single token, possibly wrapped in parentheses, can
        # serve as the exponent or the denominator.
        if t[i] != '(':
            return t[i], i+1
        start = i
        while t[i] == '(':
            i += 1
        token = t[i]
        stop = i + 1 + (i-start)
        for j in range(i+1, stop):
            if t[j] != ')':
                raise ValueError
        return token, stop

    def expr(level):
        nonlocal pos, floors, active
        before = floors
        token = t[pos]
        pos += 1
        if token == '-' or token == '+':
            p = expr(3)
            if token == '-':
                p = tuple(-x for x in p)
        else:
            if token == '(':
                p = expr(1)
                if t[pos] != ')':
                    raise ValueError
                pos += 1
            elif token == 'x':
                p = _X
            elif grid and token == 'y':
                p = _Y
            else:
                p = (number(token), 0, 0, 0)
            if pos < end and t[pos] == '^':
                exponent, pos = atom(pos+1)
                if exponent not in ('2', '3'):
                    raise ValueError
                if p is _X:
                    p = (0, 0, 1, 0) if exponent == '2' else (0, 0, 0, 1)
                else:
                    square = _times(p, p)
                    p = square if exponent == '2' else _times(square, p)

        while pos < end:
            op = t[pos]
            if level <= 2 and op == '*':
                pos += 1
                p = _times(p, expr(3))
            elif level <= 2 and op == ':':
                # Floor division binds like multiplication. A previous
                # floor in this numerator is illegal even if cancelled.
                if not rounded or before != floors:
                    raise ValueError
                divisor, pos = atom(pos+1)
                found = line(p, divisor)
                if active is not None and found != active:
                    raise ValueError
                active = found
                floors += 1
                p = _Y
            elif level == 1 and op in ('+', '-'):
                pos += 1
                p = _plus(p, expr(2), 1 if op == '+' else -1)
            else:
                break
        return p

    def poly(l, r, level=1):
        nonlocal pos, end
        # A skewed tree can put every operator on one path. Paired
        # numerators start a level deeper because of the enclosing floor.
        if r-l > 33-level and sum(s in ('+', '-', '*', '^', ':') for s in t[l:r]) > 32-level:
            raise ValueError
        pos, end = l, r
        p = expr(level)
        if pos != r:
            raise ValueError
        return p

    def charge(span):
        p = poly(*span) if span else _ZERO
        if max(p) > 10**6 or min(p) < -10**6:
            raise ValueError
        return p

    def comparison(l, r):
        l, r = unwrap(l, r)
        for j in range(l, r):
            op = t[j]
            if op in ('<', '>', '[', ']', '==', '!='):
                if op == '[':
                    op = '<='
                elif op == ']':
                    op = '>='
                return op, (l, j), (j+1, r)
        raise ValueError

    def edge(l, r):
        # Require a final //number whose numerator is a multiplicative
        # expression. An ungrouped leading addition changes the root.
        l, r = unwrap(l, r)
        j = r-1
        while j > l and t[j] == ')':
            j -= 1
        sep = j - (r-1-j) - 1
        if sep <= l or t[sep] != ':':
            raise ValueError
        divisor, stop = atom(sep+1)
        if stop != r:
            raise ValueError
        return line(poly(l, sep, 2), divisor)

    if grid:
        def clauses(l, r, depth=0):
            if depth > 24:
                raise ValueError
            l, r = unwrap(l, r)
            start, level = l, 0
            for j in range(l, r):
                if t[j] == 'and' and not level:
                    yield from clauses(start, j, depth+1)
                    start = j+1
                elif t[j] == '(':
                    level += 1
                elif t[j] == ')':
                    level -= 1
            if start == l:
                yield comparison(l, r)
            else:
                yield from clauses(start, r, depth+1)

        rules = []
        if test:
            for op, a, b in clauses(*test):
                p = _wide(_plus(poly(*a), poly(*b), -1))
                w, u, v = -p[0], p[1], p[2]
                if any(p[3:]) or abs(u)>_LIMIT or abs(v)>_LIMIT or op == '!=':
                    return None
                if op in ('<', '<=', '=='):
                    rules.append((u, v, w - (op == '<')))
                if op in ('>', '>=', '=='):
                    rules.append((-u, -v, -w - (op == '>')))
                if len(rules) > 48 or abs(rules[-1][2]) > 10**30:
                    return None
        return 'grid', (n, params['h'], tuple(rules), _wide(charge(yes)))
    if test is None:
        rounded = True
        p = _wide(charge(yes))
        return 'rounded', (n, *(active or (0, 0, 1)), p)
    op, a, b = comparison(*test)
    if ':' in t[a[0]:a[1]]:
        active = edge(*a)
        right = edge(*b)
        rounded = True
        return 'paired', (n, active, op, right, _wide(charge(yes)), _wide(charge(no)))
    p = _plus(poly(*a), poly(*b), -1)
    if p[3] or max(p)>10**30 or min(p)<-10**30:
        return None
    return 'rate', (n, ('if', op, p[2], p[1], p[0], _horner(charge(yes)),
                        _horner(charge(no))))
