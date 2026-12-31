"""Read validated affine assignments as packed integer coefficient rows."""

from struct import Struct


def _literal(token):
    if not token.isdecimal() or (len(token) > 1 and token[0] == "0"):
        raise ValueError("expected a decimal literal")
    value = int(token)
    if value > 1000000:
        raise ValueError("literal outside the input range")
    return value


def _expression(text, rows):
    tokens = text.split()
    if len(tokens) == 1:
        token = tokens[0]
        value = rows.get(token)
        return value if value is not None else _literal(token)

    # A frame holds completed additive terms and the current signed product.
    # Track name occurrences separately so cancellation never licenses a
    # syntactically nonconstant multiplier.
    stack = []
    subtotal, product = 0, 1
    sum_named = product_named = False
    need_factor = True
    stream = iter(tokens)
    for token in stream:
        if need_factor:
            if token == "(":
                stack.append((subtotal, product, sum_named, product_named))
                subtotal, product = 0, 1
                sum_named = product_named = False
                continue
            if token == "-":
                value = -_literal(next(stream, ""))
                named = False
            else:
                value = rows.get(token)
                named = value is not None
                if not named:
                    value = _literal(token)
        elif token == "*":
            need_factor = True
            continue
        elif token == "+" or token == "-":
            subtotal += product
            sum_named = sum_named or product_named
            product = 1 if token == "+" else -1
            product_named = False
            need_factor = True
            continue
        elif token == ")" and stack:
            value = subtotal + product
            named = sum_named or product_named
            subtotal, product, sum_named, product_named = stack.pop()
        else:
            raise ValueError("expected an arithmetic operator")

        if named and product_named:
            raise ValueError("both factors contain variables")
        product *= value
        product_named = product_named or named
        need_factor = False

    if stack or need_factor:
        raise ValueError("unfinished expression")
    return subtotal + product


def parse(source, names):
    """Return the rows in names order, with the constant in the last column."""
    d = len(names)
    # Substitute distinct powers of 2**32 for the original variables.
    rows = {name: 1 << (32 * (d - i)) for i, name in enumerate(names)}

    # Separate arithmetic tokens in one pass per punctuation character over
    # the block. Augmented operators leave their sign just before the equals.
    text = source.replace("(", " ( ").replace(")", " ) ")
    text = text.replace("+", " + ").replace("-", " - ").replace("*", " * ")
    for line in text.splitlines():
        lhs, sep, rhs = line.partition("=")
        lhs = lhs.rstrip()
        if not lhs or not sep:
            raise ValueError("missing assignment")
        if "," in lhs:
            targets = [part.strip() for part in lhs.split(",")]
            values = [_expression(part, rows) for part in rhs.split(",")]
            if len(targets) != len(values) or len(set(targets)) != len(targets):
                raise ValueError("invalid simultaneous assignment")
            for name, value in zip(targets, values):
                if name not in rows:
                    raise ValueError("unknown target")
                rows[name] = value
            continue

        op = lhs[-1]
        if op in "+-*":
            lhs = lhs[:-1].rstrip()
        if lhs not in rows:
            raise ValueError("unknown target")
        if op == "*":
            # The target already supplies the variable factor.
            rows[lhs] *= _expression(rhs, {})
        elif op == "+":
            rows[lhs] += _expression(rhs, rows)
        elif op == "-":
            rows[lhs] -= _expression(rhs, rows)
        else:
            rows[lhs] = _expression(rhs, rows)

    # Add half a radix to every signed digit before separating the lanes.
    # Toggling each sign bit converts the biased digits to two's complement.
    width = d + 1
    bias = int.from_bytes(b"\x80\x00\x00\x00" * width, "big")
    unpack = Struct(f">{width}i").unpack
    return tuple(unpack(((row + bias) ^ bias).to_bytes(4 * width, "big"))
                 for row in rows.values())
