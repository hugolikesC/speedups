"""Read a restricted assignment block into exact affine rows."""


def _expression(text, values, constant_only=False):
    text = text.strip()
    # Copies, swaps and literal increments need no operator scanning.
    value = values.get(text)
    if value is not None:
        if constant_only:
            raise ValueError("expected a constant multiplier")
        return value
    if text.isdecimal() or (text.startswith('-') and text[1:].isdecimal()):
        return int(text)

    # The grammar has only single-character operators and parentheses.
    # Keep a sum and a signed product for each open parenthesis.
    tokens = iter(text.replace('(', ' ( ').replace(')', ' ) ')
                  .replace('+', ' + ').replace('-', ' - ').replace('*', ' * ').split())
    stack = []
    total = term = 0
    op = '+'
    has_name = in_term = False
    while True:
        atom = next(tokens, None)
        if atom == '(':
            stack.append((total, term, op, has_name, in_term))
            total = term = 0
            op = '+'
            has_name = in_term = False
            continue
        if atom == '-':
            literal = next(tokens, '')
            wrappers = 0
            while literal == '(':
                wrappers += 1
                literal = next(tokens, '')
            if not literal or not literal[0].isdecimal():
                raise ValueError("expected integer after unary minus")
            value = -int(literal)
            while wrappers:
                if next(tokens, None) != ')':
                    raise ValueError("expected integer after unary minus")
                wrappers -= 1
            variable = False
        elif atom is not None and atom[0].isdecimal():
            value = int(atom)
            variable = False
        else:
            value = values.get(atom)
            if value is None or constant_only:
                raise ValueError("unexpected operand")
            variable = True

        while True:
            if op == '*':
                if variable and in_term:
                    raise ValueError("nonlinear product")
                term *= value
                in_term = in_term or variable
            else:
                total += term
                term = value if op == '+' else -value
                in_term = variable
            has_name = has_name or variable
            op = next(tokens, None)
            if op is None:
                if stack:
                    raise ValueError("missing closing parenthesis")
                return total + term
            if op != ')':
                if op not in ('+', '-', '*'):
                    raise ValueError("expected arithmetic operator")
                break
            if not stack:
                raise ValueError("unexpected closing parenthesis")
            value, variable = total + term, has_name
            total, term, op, has_name, in_term = stack.pop()


def _rows(values):
    width = len(values)
    zeros = (0,) * width
    # Cache linear parts only for this call. Offsets need not be equal.
    known = {0: zeros}
    for i in range(width):
        known[1 << (21*i)] = zeros[:i] + (1,) + zeros[i+1:]
    rows = []
    for packed in values.values():
        linear = (packed + 1048576) >> 21
        offset = packed - (linear << 21)
        coefficients = known.get(linear)
        if coefficients is None:
            digits = [0] * width
            rest = linear
            i = 0
            while rest:
                quotient = (rest + 1048576) >> 21
                digits[i] = rest - (quotient << 21)
                rest = quotient
                i += 1
            coefficients = tuple(digits)
            known[linear] = coefficients
        rows.append(coefficients + (offset,))
    return tuple(rows)


def parse(source, names):
    """Return coefficient rows followed by their offsets in names order."""
    # Substitute B**(i+1) for each original variable, with B = 2**21.
    # Affine arithmetic preserves this encoding even when temporary terms
    # have large coefficients. Decode only the final bounded digits.
    values = {name: 1 << (21*(i+1)) for i, name in enumerate(names)}
    for line in source.splitlines():
        left, equal, right = line.partition('=')
        left = left.rstrip()
        if not left or not equal:
            raise ValueError("expected assignment")
        if ',' in left:
            targets = [name.strip() for name in left.split(',')]
            if len(set(targets)) != len(targets) or any(t not in values for t in targets):
                raise ValueError("invalid assignment targets")
            pending = [_expression(text, values) for text in right.split(',')]
            if len(targets) != len(pending):
                raise ValueError("unequal assignment lengths")
            values.update(zip(targets, pending))
        else:
            op = left[-1]
            if op in ('+', '-', '*'):
                left = left[:-1].rstrip()
            else:
                op = '='
            if left not in values:
                raise ValueError("unknown assignment target")
            value = _expression(right, values, op == '*')
            if op == '+':
                value = values[left] + value
            elif op == '-':
                value = values[left] - value
            elif op == '*':
                value = values[left] * value
            values[left] = value
    return _rows(values)
