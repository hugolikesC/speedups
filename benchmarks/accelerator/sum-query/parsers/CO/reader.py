"""Read a valid single-line integer sum query without executing it."""


def _arithmetic(text, rows):
    # Whitespace has already been removed. A field stays a single token.
    tokens = (text.replace("(", " ( ").replace(")", " ) ")
              .replace("+", " + ").replace("-", " - ").replace("*", " * ").split())
    tokens.append(")")
    pending = [None]
    value = None
    negative = False
    for token in tokens:
        if token == "(":
            pending.append(None)
        elif token == "-" and value is None:
            # The only legal operand of a unary minus is an integer literal.
            negative = True
        elif token in ("+", "-", "*", ")"):
            # Fold equal precedence to the left. Multiplication alone may
            # pass an earlier addition or subtraction in the same group.
            while pending[-1] is not None and (token != "*" or pending[-1][0] == "*"):
                op, left = pending.pop()
                value = (op, left, value)
            if token == ")":
                pending.pop()
            else:
                pending.append((token, value))
                value = None
        elif token[-1] == "]":
            value = ("col", rows[token[:-3]], int(token[-2]))
        else:
            value = -int(token) if negative else int(token)
            negative = False
    return value


def parse(source):
    """Return ordered table names, parent-first edges and the exact expression."""
    # The first membership keyword has mandatory spaces on both sides.
    # Splitting here avoids mistaking part of an identifier for a keyword.
    boundary = source.index(" in ")
    head, first = source[:boundary].rsplit(None, 1)
    # The header now ends with the first loop's three-letter "for" token.
    formula = head[head.index("(") + 1:-3].replace(" ", "")
    tail = source[boundary + 4:source.rindex(")")]
    words = tail.replace("[", " ").replace("]", " ").split()
    rows = {first: 0}
    if len(words) == 1:
        return (words[0],), (), _arithmetic(formula, rows)
    names = [words[0]]
    edges = []
    i = 1
    while i < len(words):
        row = words[i + 1]
        rows[row] = len(names)
        names.append(words[i + 3])
        i += 4
        if i == len(words) or words[i] != "if":
            edges.append((0, 0, "*", 0))
            continue

        left = words[i + 1]
        a = int(words[i + 2])
        op = words[i + 3]
        i += 4
        # Replacing the closing bracket separated the left index from the
        # comparison. The right identifier may still touch its operator.
        if op[-1] in "<>=":
            right = words[i]
            i += 1
        else:
            cut = 2 if op[1] == "=" else 1
            right = op[cut:]
            op = op[:cut]
        b = int(words[i])
        i += 1
        if left == row:
            if op[0] == "<":
                op = ">" + op[1:]
            elif op[0] == ">":
                op = "<" + op[1:]
            edges.append((rows[right], b, op, a))
        else:
            edges.append((rows[left], a, op, b))
    return tuple(names), tuple(edges), _arithmetic(formula, rows)
