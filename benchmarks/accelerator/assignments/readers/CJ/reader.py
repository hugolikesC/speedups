"""Read a short, validated block of affine integer assignments."""

from struct import Struct


def _expression(text, pos, rows):
    """Read a sum up to the end or a closing parenthesis."""
    end = len(text)
    total = 0
    factor = 1
    term_has_name = False
    has_name = False
    while pos < end:
        ch = text[pos]
        if ch == "-":
            factor = -factor
            pos += 1
            ch = text[pos]
        if ch == "(":
            value, pos, variable = _expression(text, pos + 1, rows)
            if pos == end or text[pos] != ")":
                raise ValueError("unclosed group")
            pos += 1
        else:
            begin = pos
            pos += 1
            while pos < end and (text[pos].isalnum() or text[pos] == "_"):
                pos += 1
            token = text[begin:pos]
            variable = ch.isalpha()
            if variable:
                value = rows[token]
            elif ch.isdigit():
                value = int(token)
            else:
                raise ValueError("expected a name or integer")

        if variable:
            if term_has_name:
                raise ValueError("nonlinear product")
            term_has_name = has_name = True

        # Delay addition until the entire signed product is known.
        if pos < end and text[pos] == "*":
            factor *= value
            pos += 1
            continue
        if factor == 1:
            total += value
        elif factor == -1:
            total -= value
        else:
            total += factor * value
        if pos == end or text[pos] == ")":
            return total, pos, has_name
        op = text[pos]
        if op != "+" and op != "-":
            raise ValueError("expected arithmetic operator")
        factor = 1 if op == "+" else -1
        term_has_name = False
        pos += 1
    raise ValueError("missing operand")


def _value(text, rows, constant=False):
    # Simple transfers and literal increments need no expression scan.
    row = rows.get(text)
    if row is not None:
        if constant:
            raise ValueError("variable multiplier")
        return row
    if text.isdigit():
        return int(text)
    value, end, variable = _expression(text, 0, rows)
    if end != len(text) or (constant and variable):
        raise ValueError("invalid expression")
    return value


def parse(source, names):
    """Return coefficients in names order, with the constant in the last slot."""
    d = len(names)
    # The original variable at index i is represented by B**(d-i), B=2**32.
    # Literals use the units position. Keep full precision until final output.
    rows = {name: 1 << (32 * (d - i)) for i, name in enumerate(names)}
    for line in source.replace(" ", "").split("\n"):
        left, right = line.split("=")
        if "," in left:
            targets = left.split(",")
            parts = right.split(",")
            if len(targets) != len(parts):
                raise ValueError("mismatched assignment")
            if len(targets) == 2:
                rows[targets[0]], rows[targets[1]] = _value(parts[0], rows), _value(parts[1], rows)
            else:
                values = [_value(part, rows) for part in parts]
                rows.update(zip(targets, values))
            continue

        op = left[-1]
        if op == "+":
            rows[left[:-1]] += _value(right, rows)
        elif op == "-":
            rows[left[:-1]] -= _value(right, rows)
        elif op == "*":
            rows[left[:-1]] *= _value(right, rows, constant=True)
        else:
            rows[left] = _value(right, rows)

    # Bias every signed coefficient into an unsigned 32-bit digit, then
    # flip each sign bit to obtain the usual signed representation.
    width = d + 1
    bias = int.from_bytes(b"\x80\x00\x00\x00" * width, "big")
    unpack = Struct(f">{width}i").unpack
    return tuple(unpack(((code + bias) ^ bias).to_bytes(4 * width, "big"))
                 for code in rows.values())
