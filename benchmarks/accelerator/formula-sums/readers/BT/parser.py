"""Read bounded integer sums on their first call, or decline with None.

The caller has already checked the ASCII alphabet and parameter dictionary.
Split operators in C using four markers outside that alphabet. Each arithmetic
operand is reduced as it is read. No expression tree or generated code is used.

Monomials x**i * y**j have integer key 4*i + 5*j. Through degree three the
keys are distinct, add under multiplication and reach 16 only at overflow.
Only nonzero coefficients occupy entries. A rounded quantity takes y's slot.
"""

_LIMIT = 10**15
_INTERMEDIATE = 10**60
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_ZERO = (0,) * 10


def _add(p, q, sign):
    # Operands are private to the current reduction.
    for k, v in q.items():
        c = p.get(k, 0) + sign*v
        if abs(c) > _INTERMEDIATE:
            raise ValueError
        if c:
            p[k] = c
        else:
            del p[k]
    return p


def _mul(p, q):
    out = {}
    for i, a in p.items():
        for j, b in q.items():
            k = i + j
            if k >= 16:
                raise ValueError
            c = out.get(k, 0) + a*b
            if abs(c) > _INTERMEDIATE:
                raise ValueError
            if c:
                out[k] = c
            else:
                del out[k]
    return out


def _ungroup(seq):
    # Remove only parentheses that enclose the entire comparison or choice.
    while seq[0] == '(' and seq[-1] == ')':
        level = 0
        for i, op in enumerate(seq):
            level += (op == '(') - (op == ')')
            if not level:
                break
        if i != len(seq) - 1:
            break
        seq = seq[1:-1]
    return seq


def _horner(c):
    val = c[6]
    for term in (c[3], c[1], c[0]):
        if val:
            val = ('*', val, 'x')
            if term:
                val = ('+', val, term)
        else:
            val = term
    return val


def _number(word, params, used):
    if word.isdecimal():
        if len(word) > 16 or (word[0] == '0' and len(word) > 1):
            raise ValueError
        val = int(word)
        if val > _LIMIT:
            raise ValueError
        return val
    val = params[word]
    used.add(word)
    return val


def _literal(t, i):
    # Parentheses around a single divisor or exponent do not change it.
    if t[i] != '(':
        return t[i], i+1
    first = i
    while t[i] == '(':
        i += 1
    word = t[i]
    for _ in range(i - first):
        i += 1
        if t[i] != ')':
            raise ValueError
    return word, i+1


def _expr(t, i, prec, state):
    # Precedence 0 reads a sum, 1 a product, 2 a signed power.
    params, used, grid, lines = state
    before = len(lines)
    begin = i
    neg = False
    while t[i] in ('+', '-'):
        neg ^= t[i] == '-'
        i += 1
    signed = i != begin
    word = t[i]
    i += 1
    root_floor = False
    if word == '(':
        p, i, root_floor = _expr(t, i, 0, state)
        if t[i] != ')':
            raise ValueError
        i += 1
    elif word == 'x':
        p = {4: 1}
    elif word == 'y' and grid:
        p = {5: 1}
    else:
        v = _number(word, params, used)
        p = {0: v} if v else {}
    if t[i] == '^':
        exponent, i = _literal(t, i+1)
        if exponent not in ('2', '3'):
            raise ValueError
        square = _mul(p, p)
        p = square if exponent == '2' else _mul(square, p)
        root_floor = False
    if signed:
        root_floor = False
        if neg:
            for k in p:
                p[k] = -p[k]
    while prec < 2:
        op = t[i]
        if op == '~':
            # A second floor inside the numerator is invalid even
            # when cancellation removed all its coefficients.
            if grid or before != len(lines) or len(p) > 2:
                raise ValueError
            for k, v in p.items():
                if k not in (0, 4) or abs(v) > _LIMIT:
                    raise ValueError
            divisor, i = _literal(t, i+1)
            den = _number(divisor, params, used)
            if den <= 0:
                raise ValueError
            lines.append((p.get(4, 0), p.get(0, 0), den))
            p, root_floor = {5: 1}, True
        elif op == '*':
            q, i, _ = _expr(t, i+1, 2, state)
            p, root_floor = _mul(p, q), False
        elif not prec and op in ('+', '-'):
            q, i, _ = _expr(t, i+1, 1, state)
            p, root_floor = _add(p, q, 1 if op == '+' else -1), False
        else:
            break
    return p, i, root_floor


def _arithmetic(t, state):
    # Grid bounds and constant branches often need no operator handling.
    if len(t) == 1:
        word = t[0]
        if word == 'x':
            return {4: 1}, False
        if word == 'y' and state[2]:
            return {5: 1}, False
        value = _number(word, state[0], state[1])
        return ({0: value} if value else {}), False
    # At most 31 operators means at most 32 nodes on any path.
    ops = ('+', '-', '^', '*', '~')
    if len(t) > 32 and sum(t.count(k) for k in ops) > 31:
        # A path can enter only one term of a long sum. Count every
        # outer binary sign and all operators of the largest term.
        t = _ungroup(t)
        level = signs = size = largest = 0
        for i, word in enumerate(t):
            if word in ('+', '-') and not level and i and t[i-1] not in ops:
                signs += 1
                largest = max(largest, size)
                size = 0
            elif word in ops:
                size += 1
            else:
                level += (word == '(') - (word == ')')
        if signs + max(size, largest) > 31:
            raise ValueError
    t.append('')
    p, stop, floor = _expr(t, 0, 0, state)
    if stop != len(t)-1:
        raise ValueError
    return p, floor


def _weights(t, state):
    if t is None:
        return _ZERO
    p, _ = _arithmetic(t, state)
    if any(abs(v) > 10**6 for v in p.values()):
        raise ValueError
    return tuple(map(p.get, _ORDER, _ZERO))


def _comparison(t, state):
    t = _ungroup(t)
    for i, op in enumerate(t):
        if op in ('<', '>', '[', ']', '==', '!='):
            if op == '[':
                op = '<='
            elif op == ']':
                op = '>='
            p, first = _arithmetic(t[:i], state)
            q, second = _arithmetic(t[i+1:], state)
            if first and second:
                return op, None
            if state[3]:
                raise ValueError
            return op, _add(p, q, -1)
    raise ValueError


def _parse(s, params):
    n = params['n']
    if (n < 0 or s[-1] != ')' or '^' in s or '~' in s or '[' in s or ']' in s):
        return None
    if 'if' in s:
        s = s.replace('<=', ' [ ').replace('>=', ' ] ')
        s = s.replace('<', ' < ').replace('>', ' > ')
        s = s.replace('==', ' == ').replace('!=', ' != ')
    s = s.replace('**', ' ^ ').replace('*', ' * ').replace('//', ' ~ ')
    s = s.replace('+', ' + ').replace('-', ' - ')
    tokens = s.replace('(', ' ( ').replace(')', ' ) ').split()
    # Non-parenthesis tokens bound node count. Limit nesting separately.
    if tokens[0] != 'sum' or tokens[1] != '(':
        return None
    if len(tokens) > 320 and (tokens.count('(') > 190 or
                            len(tokens)-tokens.count('(')-tokens.count(')') > 320):
        return None
    if tokens[2] == '(' and tokens[-2] == ')' and tokens[-3] not in ('n', 'h'):
        tokens = tokens[:2] + _ungroup(tokens[2:-1]) + [')']
    loop = tokens.index('for')
    if tokens[loop:loop+7] != ['for', 'x', 'in', 'range', '(', 'n', ')']:
        return None
    used = {'n'}
    after = loop + 7
    grid = tokens[after] == 'for'
    if grid:
        if tokens[after:after+7] != ['for', 'y', 'in', 'range', '(', 'h', ')']:
            return None
        if params['h'] < 0:
            return None
        used.add('h')
        after += 7

    charge = tokens[2:loop]
    other = test = None
    if after != len(tokens) - 1:
        if tokens[after] != 'if':
            return None
        test = tokens[after+1:-1]
    elif 'if' in charge:
        if grid:
            return None
        charge = _ungroup(charge)
        begin = charge.index('if')
        end = charge.index('else', begin+1)
        test, other = charge[begin+1:end], charge[end+1:]
        charge = charge[:begin]

    lines = []
    state = params, used, grid, lines
    if grid:
        rules = []
        if test is not None:
            test = _ungroup(test)
            test.append('and')
            start = 0
            while start < len(test):
                end = test.index('and', start)
                op, p = _comparison(test[start:end], state)
                if op == '!=' or any(k > 5 for k in p):
                    return None
                u, v, w = p.get(4, 0), p.get(5, 0), -p.get(0, 0)
                if abs(u) > _LIMIT or abs(v) > _LIMIT:
                    return None
                if op in ('<', '<=', '=='):
                    rules.append((u, v, w - (op == '<')))
                if op in ('>', '>=', '=='):
                    rules.append((-u, -v, -w - (op == '>')))
                if abs(rules[-1][2]) > 10**30 or len(rules) > 48:
                    return None
                start = end+1
        answer = 'grid', (n, params['h'], tuple(rules), _weights(charge, state))
    elif test is None:
        c = _weights(charge, state)
        answer = 'rounded', (n, *(lines[0] if lines else (0, 0, 1)), c)
    else:
        op, p = _comparison(test, state)
        if p is None:
            right = lines.pop()
            yes, no = _weights(charge, state), _weights(other, state)
            answer = 'paired', (n, lines[0], op, right, yes, no)
        else:
            if any(k > 8 or abs(v) > 10**30 for k, v in p.items()):
                return None
            yes, no = _weights(charge, state), _weights(other, state)
            if lines:
                return None
            tree = ('if', op, p.get(8, 0), p.get(4, 0), p.get(0, 0),
                    _horner(yes), _horner(no))
            answer = 'rate', (n, tree)
    if len(used) != len(params) or (len(lines) > 1 and lines.count(lines[0]) != len(lines)):
        return None
    return answer


def read(source, params):
    """Return a plain arithmetic request for supported syntax, else None."""
    try:
        return _parse(source, params)
    except (ValueError, KeyError, IndexError, RecursionError):
        return None
