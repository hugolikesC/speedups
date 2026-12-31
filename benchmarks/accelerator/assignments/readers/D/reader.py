"""Non-executing reader for bounded affine assignment blocks."""


def _expression(text, values, constant=False):
    text = text.strip()
    if not constant:
        value = values.get(text)
        if value is not None:
            return value
    if text.isdecimal() or (text.startswith("-") and text[1:].isdecimal()):
        return int(text)

    # A frame holds finished terms and one signed product. Keep syntactic
    # variable flags even if an expression such as x-x has value zero.
    tokens = (text.replace("(", " ( ").replace(")", " ) ")
              .replace("+", " + ").replace("-", " - ").replace("*", " * "))
    stack = []
    total, term = 0, 1
    has_name = term_has_name = False
    operand = True
    for token in tokens.split():
        if operand:
            if token == "-":
                term = -term
                continue
            if token == "(":
                stack.append((total, term, has_name, term_has_name))
                total, term = 0, 1
                has_name = term_has_name = False
                continue
            if token.isdecimal():
                value, variable = int(token), False
            elif token in values:
                value, variable = values[token], True
            else:
                raise ValueError("Expected a number or known variable")
        else:
            if token == "*":
                operand = True
                continue
            if token == "+" or token == "-":
                total += term
                term = 1 if token == "+" else -1
                term_has_name = False
                operand = True
                continue
            if token != ")" or not stack:
                raise ValueError("Expected a binary operator")
            value, variable = total + term, has_name
            total, term, has_name, term_has_name = stack.pop()
        if variable:
            if constant or term_has_name:
                raise ValueError("A product needs a constant factor")
            has_name = term_has_name = True
        term *= value
        operand = False
    if operand or stack:
        raise ValueError("Incomplete expression")
    return total + term


def parse(source, names):
    """Read valid blocks with final coefficients and offsets bounded by 10**6."""
    # Evaluate the affine forms at successive powers of 2**21. The units
    # digit holds the offset. All arithmetic is exact until final decoding.
    values = {name: 1 << (21 * i) for i, name in enumerate(names, 1)}
    for line in source.splitlines():
        left, right = line.split("=")
        left = left.rstrip()
        if "," in left:
            targets = [s.strip() for s in left.split(",")]
            parts = right.split(",")
            if len(targets) != len(parts) or any(t not in values for t in targets):
                raise ValueError("Invalid parallel assignment")
            results = [_expression(part, values) for part in parts]
            values.update(zip(targets, results))
            continue

        if not left:
            raise ValueError("Missing assignment target")
        op = left[-1]
        target = left[:-1].rstrip() if op in "+-*" else left
        if target not in values:
            raise ValueError("Unknown target")
        value = _expression(right, values, op == "*")
        if op == "+":
            value = values[target] + value
        elif op == "-":
            value = values[target] - value
        elif op == "*":
            value = values[target] * value
        values[target] = value

    rows = []
    slots = range(-1, len(names))
    for name in names:
        encoded = values[name]
        row = [0] * (len(names) + 1)
        for slot in slots:
            # Bias by half the base so the low 21 bits hold a nonnegative
            # digit and the arithmetic shift leaves the exact next quotient.
            shifted = encoded + 1_048_576
            row[slot] = (shifted & 2_097_151) - 1_048_576
            encoded = shifted >> 21
            if encoded == 0:
                break
        rows.append(tuple(row))
    return tuple(rows)
