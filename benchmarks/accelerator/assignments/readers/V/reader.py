"""Read affine assignments without executing source or constructing a code object."""


def _expression(text, symbols):
    """Return a packed affine row and whether the syntax contains a name."""
    text = text.strip()
    atom = symbols.get(text)
    if atom is not None:
        return atom, True
    if text.isdecimal():
        return int(text), False

    # Spaces isolate all punctuation, including adjacent binary and unary minus.
    tokens = (
        text.replace("+", " + ").replace("-", " - ").replace("*", " * ")
        .replace("(", " ( ").replace(")", " ) ").split()
    )
    frames = []
    subtotal = 0
    term = 1
    sum_has_name = term_has_name = False
    need_atom = True
    for token in tokens:
        if need_atom:
            if token == "(":
                frames.append((subtotal, term, sum_has_name, term_has_name))
                subtotal = 0
                term = 1
                sum_has_name = term_has_name = False
                continue
            if token == "-":
                term = -term
                continue
            atom = symbols.get(token)
            has_name = atom is not None
            if not has_name:
                if not token.isdecimal():
                    raise ValueError("expected a name or decimal integer")
                atom = int(token)
        elif token == "*":
            need_atom = True
            continue
        elif token == "+" or token == "-":
            subtotal += term
            sum_has_name = sum_has_name or term_has_name
            term = 1 if token == "+" else -1
            term_has_name = False
            need_atom = True
            continue
        elif token == ")" and frames:
            atom = subtotal + term
            has_name = sum_has_name or term_has_name
            subtotal, term, sum_has_name, term_has_name = frames.pop()
        else:
            raise ValueError("expected an arithmetic operator")

        if term_has_name and has_name:
            raise ValueError("product requires a constant operand")
        term *= atom
        term_has_name = term_has_name or has_name
        need_atom = False

    if need_atom or frames:
        raise ValueError("incomplete expression")
    return subtotal + term, sum_has_name or term_has_name


def parse(source, names):
    """Return the exact affine matrix in the caller's variable order."""
    # At radix B = 2**21, the constant occupies position 0 and variable
    # i starts at B**(i+1). Never round or truncate intermediate products.
    symbols = {name: 1 << (21 * (i + 1)) for i, name in enumerate(names)}
    for line in source.splitlines():
        left, sep, right = line.partition("=")
        left = left.rstrip()
        if not sep or not left:
            raise ValueError("expected assignment")
        if "," in left:
            targets = [name.strip() for name in left.split(",")]
            if any(name not in symbols for name in targets):
                raise ValueError("unknown target")
            # No commas can occur within a scalar expression. Materialize
            # every value before changing any binding on this line.
            values = [_expression(part, symbols)[0] for part in right.split(",")]
            if len(targets) != len(values):
                raise ValueError("unequal assignment lengths")
            symbols.update(zip(targets, values))
            continue

        op = left[-1]
        if op in "+-*":
            left = left[:-1].rstrip()
        if left not in symbols:
            raise ValueError("unknown target")
        value, has_name = _expression(right, symbols)
        if op == "+":
            value = symbols[left] + value
        elif op == "-":
            value = symbols[left] - value
        elif op == "*":
            if has_name:
                raise ValueError("multiplier must be constant")
            value = symbols[left] * value
        symbols[left] = value

    # Final digits have magnitude <= 1000000, strictly below half a radix.
    # Index -1 writes the constant directly into the last output column.
    matrix = []
    for name in names:
        packed = symbols[name]
        row = [0] * (len(names) + 1)
        index = -1
        while packed:
            packed += 1048576
            row[index] = (packed & 2097151) - 1048576
            packed >>= 21
            index += 1
        matrix.append(tuple(row))
    return tuple(matrix)
