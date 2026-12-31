"""Read a bounded block of integer affine assignments without executing it."""

from struct import Struct


def _group(tokens, values, nested):
    """Read a sum of signed products, returning its value and variable use."""
    total = 0
    term = 1
    used = active = False
    need_factor = True
    for token in tokens:
        if need_factor:
            if token == "-":
                term = -term
                continue
            if token == "(":
                value, variable = _group(tokens, values, True)
            elif token.isdecimal():
                value, variable = int(token), False
            else:
                value = values.get(token)
                if value is None:
                    raise ValueError("expected a number or variable")
                variable = True
            if variable and active:
                raise ValueError("variable product")
            active = active or variable
            term *= value
            need_factor = False
        elif token == "*":
            need_factor = True
        elif token == "+" or token == "-":
            total += term
            used = used or active
            term = 1 if token == "+" else -1
            active = False
            need_factor = True
        elif token == ")" and nested:
            return total + term, used or active
        else:
            raise ValueError("expected a binary operator")
    if nested or need_factor:
        raise ValueError("incomplete expression")
    return total + term, used or active


def _read(text, values):
    # Direct copies, literal increments and one-operation expressions
    # avoid the recursive path used for grouped arithmetic.
    known = values.get(text)
    if known is not None:
        return known
    if text.isdecimal() or (text.startswith("-") and text[1:].isdecimal()):
        return int(text)
    parts = (text.replace("+", " + ").replace("-", " - ").replace("*", " * ")
             .replace("(", " ( ").replace(")", " ) ").split())
    if len(parts) == 3 and parts[1] in ("+", "-", "*"):
        left, op, right = parts
        a = values.get(left)
        b = values.get(right)
        if a is None:
            a = int(left)
        elif op == "*" and b is not None:
            raise ValueError("variable product")
        if b is None:
            b = int(right)
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        return a * b
    return _group(iter(parts), values, False)[0]


def parse(source, names):
    """Return the coefficients and offset of every final variable."""
    d = len(names)
    # One base-2^32 digit per initial variable, with the units digit
    # reserved for constants. Keep all intermediate integers unbounded.
    values = {name: 1 << (32 * (d - i)) for i, name in enumerate(names)}
    for line in source.replace(" ", "").splitlines():
        lhs, _, rhs = line.partition("=")
        op = lhs[-1]
        if op == "+":
            values[lhs[:-1]] += _read(rhs, values)
        elif op == "-":
            values[lhs[:-1]] -= _read(rhs, values)
        elif op == "*":
            # The right side of *= must contain no variable.
            values[lhs[:-1]] *= _read(rhs, {})
        elif "," in lhs:
            # Materialize every old-state value before the first write.
            results = [_read(text, values) for text in rhs.split(",")]
            values.update(zip(lhs.split(","), results))
        else:
            values[lhs] = _read(rhs, values)

    if d == 1:
        slope, shifted = divmod(values[names[0]] + (1 << 31), 1 << 32)
        return ((slope, shifted - (1 << 31)),)

    # Bias each final digit into unsigned range without carries, then
    # flip its top bit to get the corresponding signed representation.
    bias = int.from_bytes(b"\x80\0\0\0" * (d + 1), "big")
    row = Struct(">" + "i" * (d + 1))
    return tuple(
        row.unpack(((values[name] + bias) ^ bias).to_bytes(row.size, "big"))
        for name in names
    )
