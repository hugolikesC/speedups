"""Read the restricted conditional sum language without evaluating it."""


def _expression(text, i, params, precedence):
    """Return a subtree and the first position it did not consume."""
    while text[i].isspace():
        i += 1
    token = text[i]
    negative = token == "-"
    if negative:
        # Minus in operand position is allowed only on a decimal literal.
        i += 1
        while text[i].isspace():
            i += 1
        token = text[i]

    if token == "(":
        left, i = _expression(text, i + 1, params, 0)
        i += 1
    elif token.isdigit():
        start = i
        i += 1
        while text[i].isdigit() or text[i] == "_":
            i += 1
        left = int(text[start:i])
    else:
        start = i
        i += 1
        while text[i].isalnum() or text[i] == "_":
            i += 1
        name = text[start:i]
        left = "x" if name == "x" else params[name]
    if negative:
        left = -left

    # A product's right operand is complete at the end of its atom.
    if precedence == 2:
        return left, i
    while True:
        while text[i].isspace():
            i += 1
        op = text[i]
        if op == "*":
            right, i = _expression(text, i + 1, params, 2)
        elif precedence:
            return left, i
        elif op == "+" or op == "-":
            right, i = _expression(text, i + 1, params, 1)
        elif op == "i":
            # Only 'if' is possible here. The required quadratic has two
            # plus signs and no other terms. Ignore grouping at its edges.
            start = i + 2
            end = text.index("*", start)
            a = params[text[start:end].strip(" ()\t\f")]
            start = text.index("+", end) + 1
            end = text.index("*", start)
            b = params[text[start:end].strip(" ()\t\f")]
            start = text.index("+", end) + 1
            end = start
            while text[end] not in "<>!=":
                end += 1
            c = params[text[start:end].strip(" ()\t\f")]
            comparison = text[end:end + 2] if text[end + 1] == "=" else text[end]
            start = text.index("else", end) + 4
            right, i = _expression(text, start, params, 0)
            return ("if", comparison, a, b, c, left, right), i
        else:
            return left, i
        left = (op, left, right)


def parse(source, params):
    """Read a valid sum with the fixed generator tail for x in range(n)."""
    tree, _ = _expression(source, source.index("(") + 1, params, 0)
    return params["n"], tree
