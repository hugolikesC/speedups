"""First-call reader for sums over one variable or a rectangular grid.

Tokenize the restricted alphabet with string operations. Parse each
arithmetic span directly into coefficients on a value stack. Operators
on the second stack reduce at their ordinary precedence. There is no
syntax tree or retained input. Unsupported shapes return None.
"""

_LIMIT = 10**15
_BIG = 10**60
# Pack x**i * y**j at i+8*j. Adding keys multiplies monomials. The
# largest temporary x exponent is six, so it cannot carry into y.
_KEYS = (0, 1, 8, 2, 9, 16, 3, 10, 17, 24)
_ZERO = (0,) * 10


def _add(p, q, sign):
    # Each ordinary stack entry owns its coefficients.
    for k, v in q.items():
        z = p.get(k, 0) + sign*v
        if abs(z) > _BIG:
            raise ValueError
        if z:
            p[k] = z
        else:
            p.pop(k, None)
    return p


def _product(p, q):
    out = {}
    for i, u in p.items():
        for j, v in q.items():
            k = i + j
            if (k & 7) + (k >> 3) > 3:
                raise ValueError
            z = out.get(k, 0) + u*v
            if abs(z) > _BIG:
                raise ValueError
            if z:
                out[k] = z
            else:
                out.pop(k, None)
    return out


def _unwrap(t):
    # Only remove parentheses whose matching close ends the whole span.
    while t and t[0] == '(' and t[-1] == ')':
        depth = 0
        for i, token in enumerate(t):
            if token == '(':
                depth += 1
            elif token == ')':
                depth -= 1
                if depth == 0:
                    break
        if depth or i != len(t)-1:
            break
        t = t[1:-1]
    return t


def _comparison(t):
    t = _unwrap(t)
    for i, op in enumerate(t):
        if op in ('<', '>', '[', ']', '==', '!='):
            if op == '[':
                op = '<='
            elif op == ']':
                op = '>='
            return t[:i], op, t[i+1:]
    raise ValueError


def _tests(t, depth=0):
    if depth > 24:
        raise ValueError
    if 'and' not in t:
        yield _comparison(t)
        return
    t = _unwrap(t)
    start = level = 0
    for i, word in enumerate(t):
        if word == '(':
            level += 1
        elif word == ')':
            level -= 1
        elif word == 'and' and not level:
            yield from _tests(t[start:i], depth+1)
            start = i+1
    if not start:
        raise ValueError
    yield from _tests(t[start:], depth+1)


def _arithmetic(t, mode, number, line):
    # At most 31 operations imply depth at most 32 even if all are
    # nested. The outer token cap also bounds total arithmetic nodes.
    if len(t) > 31 and sum(z in ('+', '-', '*', ':', '^') for z in t) > 31:
        raise ValueError
    t.append(')')
    ops = ['(']
    vals = []
    pending = True
    rounded = 0
    i = 0
    while i < len(t):
        tok = t[i]
        i += 1
        if pending:
            if tok in ('(', '+', '-'):
                ops.append('(' if tok == '(' else 'u'+tok)
                continue
            if tok == 'x':
                vals.append({1: 1})
            elif tok == 'y' and mode == 'grid':
                vals.append({8: 1})
            else:
                z = number(tok)
                vals.append({0: z} if z else {})
            pending = False
            continue

        if tok == '^' or tok == ':':
            # Exponents and divisors must each be a single atom, possibly
            # wrapped in parentheses. A following power binds to that
            # atom and makes it a compound expression instead.
            atom = t[i]
            i += 1
            if atom == '(':
                start = i-1
                while t[i] == '(':
                    i += 1
                count = i-start
                atom = t[i]
                i += 1
                if t[i:i+count] != [')']*count:
                    raise ValueError
                i += count
            if t[i] == '^':
                raise ValueError
        if tok == '^':
            # Powers bind before pending signs, even on a grouped base.
            if atom not in ('2', '3'):
                raise ValueError
            p = vals[-1]
            square = _product(p, p)
            vals[-1] = square if atom == '2' else _product(square, p)
            continue
        if tok not in ('+', '-', '*', ':', ')'):
            raise ValueError
        strong = tok == '*' or tok == ':'
        while ops[-1] != '(':
            op = ops[-1]
            if strong and op in ('+', '-'):
                break
            ops.pop()
            if op == 'u-':
                p = vals[-1]
                for k in p:
                    p[k] = -p[k]
            elif op != 'u+':
                q = vals.pop()
                p = vals[-1]
                if op == '*':
                    vals[-1] = _product(p, q)
                else:
                    _add(p, q, 1 if op == '+' else -1)
                if rounded > len(vals):
                    rounded = len(vals)
        if tok == ')':
            ops.pop()
            if not ops and i != len(t):
                raise ValueError
        elif tok == ':':
            # Track the highest stack position with a syntactic floor.
            # Cancellation must never make a nested floor legal.
            if mode not in ('whole', 'line') or rounded == len(vals):
                raise ValueError
            d = number(atom)
            p = vals[-1]
            if d <= 0 or any(k > 1 or abs(p[k]) > _LIMIT for k in p):
                raise ValueError
            edge = p.get(1, 0), p.get(0, 0), d
            if mode == 'line':
                # The division itself must be the outermost operation.
                if len(vals) != 1 or ops.count('(') != len(ops) or t[i:] != [')']*len(ops):
                    raise ValueError
                return edge
            if line and line[0] != edge:
                raise ValueError
            if not line:
                line.append(edge)
            rounded = len(vals)
            vals[-1] = {8: 1}
        else:
            ops.append(tok)
            pending = True
    if ops or len(vals) != 1 or mode == 'line':
        raise ValueError
    return vals[0]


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


def _read(source, params):
    # The four sentinels cannot occur in the caller's ASCII alphabet.
    # Replace compound operators before separating individual tokens.
    t = (source.replace('**', ' ^ ').replace('//', ' : ')
         .replace('<=', ' [ ').replace('>=', ' ] ')
         .replace('==', ' == ').replace('!=', ' != ')
         .replace('(', ' ( ').replace(')', ' ) ')
         .replace('+', ' + ').replace('-', ' - ').replace('*', ' * ')
         .replace('<', ' < ').replace('>', ' > ').split())
    if len(t) > 320 or t[:2] != ['sum', '('] or t[-1] != ')':
        return None
    k = t.index('for', 2)
    if t[k:k+7] != ['for', 'x', 'in', 'range', '(', 'n', ')']:
        return None
    charge = t[2:k]
    k += 7
    n = params['n']
    used = {'n'}
    grid = t[k] == 'for'
    if grid:
        if t[k:k+7] != ['for', 'y', 'in', 'range', '(', 'h', ')']:
            return None
        k += 7
        h = params['h']
        used.add('h')
    if n < 0 or (grid and h < 0):
        return None
    other = None
    cond = None
    if k != len(t)-1:
        if t[k] != 'if' or k+1 >= len(t)-1:
            return None
        cond = t[k+1:-1]
    if 'if' in charge:
        if grid or cond is not None:
            return None
        charge = _unwrap(charge)
        i, j = charge.index('if'), charge.index('else')
        charge, cond, other = charge[:i], charge[i+1:j], charge[j+1:]

    def number(word):
        if word.isdecimal():
            if len(word) > 16 or (len(word) > 1 and word[0] == '0'):
                raise ValueError
            v = int(word)
            if v > _LIMIT:
                raise ValueError
            return v
        v = params[word]
        used.add(word)
        return v

    line = []

    def weights(expr, mode):
        if expr is None:
            return _ZERO
        p = _arithmetic(expr, mode, number, line)
        if any(abs(v) > 10**6 for v in p.values()):
            raise ValueError
        return tuple(p.get(k, 0) for k in _KEYS)

    if grid:
        rules = []
        if cond is not None:
            for a, op, b in _tests(cond):
                p = _add(_arithmetic(a, 'grid', number, line),
                         _arithmetic(b, 'grid', number, line), -1)
                if op == '!=' or any(k not in (0, 1, 8) for k in p):
                    return None
                u, v, w = p.get(1, 0), p.get(8, 0), -p.get(0, 0)
                if abs(u) > _LIMIT or abs(v) > _LIMIT:
                    return None
                if op in ('<', '<=', '=='):
                    rules.append((u, v, w - (op == '<')))
                if op in ('>', '>=', '=='):
                    rules.append((-u, -v, -w - (op == '>')))
                if len(rules) > 48 or abs(rules[-1][2]) > 10**30:
                    return None
        result = 'grid', (n, h, tuple(rules), weights(charge, 'grid'))
    elif cond is None:
        c = weights(charge, 'whole')
        result = 'rounded', (n, *(line[0] if line else (0, 0, 1)), c)
    else:
        a, op, b = _comparison(cond)
        if ':' in a:
            left = _arithmetic(a, 'line', number, line)
            right = _arithmetic(b, 'line', number, line)
            line.append(left)
            result = 'paired', (n, left, op, right, weights(charge, 'whole'),
                                weights(other, 'whole'))
        else:
            p = _add(_arithmetic(a, 'rate', number, line),
                     _arithmetic(b, 'rate', number, line), -1)
            if any(k > 2 or abs(v) > 10**30 for k, v in p.items()):
                return None
            result = 'rate', (n, ('if', op, p.get(2, 0), p.get(1, 0), p.get(0, 0),
                                  _horner(weights(charge, 'rate')),
                                  _horner(weights(other, 'rate'))))
    return result if used == params.keys() else None


def read(source, params):
    """Decline unfamiliar or invalid forms so the caller can check them."""
    try:
        return _read(source, params)
    except Exception:
        return None
