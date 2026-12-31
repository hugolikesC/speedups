"""Read a restricted block of integer affine assignments without executing it."""

from struct import Struct


def _read(text, rows, scalar=False):
    tokens = text.split()
    if len(tokens) == 1:
        value = rows.get(tokens[0])
        if value is None:
            return int(tokens[0])
        if scalar:
            raise ValueError("a constant multiplier is required")
        return value
    if len(tokens) == 2 and tokens[0] == "-":
        return -int(tokens[1])
    if len(tokens) == 3 and tokens[1] in ("+", "-", "*"):
        a, op, b = tokens
        left, right = rows.get(a), rows.get(b)
        if scalar and (left is not None or right is not None):
            raise ValueError("a constant multiplier is required")
        if op == "*" and left is not None and right is not None:
            raise ValueError("nonconstant multiplier")
        if left is None:
            left = int(a)
        if right is None:
            right = int(b)
        if op == "+":
            return left + right
        if op == "-":
            return left - right
        return left * right

    # Each frame contains a sum of completed terms and the signed product
    # in progress. Keep syntax flags independent of numerical cancellation.
    stack = []
    total = 0
    product = 1
    sum_named = term_named = False
    need_operand = True
    for token in tokens:
        if need_operand:
            if token == "(":
                stack.append((total, product, sum_named, term_named))
                total = 0
                product = 1
                sum_named = term_named = False
                continue
            if token == "-":
                product = -product
                continue
            value = rows.get(token)
            named = value is not None
            if not named:
                value = int(token)
        elif token == "*":
            need_operand = True
            continue
        elif token == "+" or token == "-":
            total += product
            product = 1 if token == "+" else -1
            sum_named = sum_named or term_named
            term_named = False
            need_operand = True
            continue
        elif token == ")" and stack:
            value = total + product
            named = sum_named or term_named
            total, product, sum_named, term_named = stack.pop()
        else:
            raise ValueError("unexpected operator")

        if named:
            if scalar or term_named:
                raise ValueError("nonconstant multiplier")
            term_named = True
        product *= value
        need_operand = False

    if need_operand or stack:
        raise ValueError("incomplete expression")
    return total + product


def parse(source, names):
    """Return one coefficient row and final offset per name, in input order."""
    # In base 2**32 the last digit is the offset. Evaluating the affine
    # expressions at these integer coordinates preserves their row encoding.
    d = len(names)
    rows = {name: 1 << (32 * (d - i)) for i, name in enumerate(names)}
    spaced = (source.replace("(", " ( ").replace(")", " ) ")
              .replace("+", " + ").replace("-", " - ").replace("*", " * "))

    for line in spaced.splitlines():
        lhs, sep, rhs = line.partition("=")
        lhs = lhs.rstrip()
        if not sep or not lhs:
            raise ValueError("missing assignment")
        if "," in lhs:
            targets = [part.strip() for part in lhs.split(",")]
            parts = rhs.split(",")
            if len(targets) != len(parts) or any(name not in rows for name in targets):
                raise ValueError("invalid parallel assignment")
            values = [_read(part, rows) for part in parts]
            rows.update(zip(targets, values))
            continue

        op = lhs[-1]
        if op in ("+", "-", "*"):
            name = lhs[:-1].rstrip()
            if name not in rows:
                raise ValueError("unknown target")
            value = _read(rhs, rows, op == "*")
            if op == "+":
                rows[name] += value
            elif op == "-":
                rows[name] -= value
            else:
                rows[name] *= value
        else:
            if lhs not in rows:
                raise ValueError("unknown target")
            rows[lhs] = _read(rhs, rows)

    # Adding 2**31 in every position makes every final digit unsigned
    # and independent. Flipping the high bits yields signed 32-bit fields.
    mask = int.from_bytes(b"\x80\x00\x00\x00" * (d + 1), "big")
    layout = Struct(">" + "i" * (d + 1))
    result = []
    for name in names:
        packed = (rows[name] + mask) ^ mask
        result.append(layout.unpack(packed.to_bytes(layout.size, "big")))
    return tuple(result)
