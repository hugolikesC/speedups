"""Parse the restricted, single-line integer sum grammar without execution."""


def _formula(text, rows):
    # A frame holds the previous additive expression, its pending sign,
    # a partial product, and any minus attached to a parenthesized literal.
    frames = []
    left = sign = factor = None
    i = 0
    while True:
        negative = text[i] == "-"
        if negative:
            i += 1
        ch = text[i]
        if ch == "(":
            frames.append((left, sign, factor, negative))
            left = sign = factor = None
            i += 1
            continue
        if ch.isdigit():
            start = i
            i += 1
            while i < len(text) and text[i].isdigit():
                i += 1
            value = int(text[start:i])
        else:
            bracket = text.index("[", i)
            value = ("col", rows[text[i:bracket]], int(text[bracket + 1]))
            i = bracket + 3

        while True:
            if negative:
                if type(value) is not int:
                    raise ValueError("Expected a negative integer")
                value = -value
            if factor is not None:
                value = ("*", factor, value)
            if i < len(text) and text[i] == "*":
                factor = value
                i += 1
                break
            if sign is not None:
                value = (sign, left, value)
            if i == len(text):
                return value
            token = text[i]
            i += 1
            if token == ")":
                left, sign, factor, negative = frames.pop()
            elif token in ("+", "-"):
                left, sign, factor = value, token, None
                break
            else:
                raise ValueError("Expected an operator")


def _comparison(text, row, rows):
    start = text.index("[")
    first = text[:start]
    a = int(text[start + 1])
    op_start = start + 3
    op_end = op_start + 1 + (text[op_start + 1] == "=")
    op = text[op_start:op_end]
    second = text[op_end:-3]
    b = int(text[-2])
    if first == row:
        if op[0] == "<":
            op = ">" + op[1:]
        elif op[0] == ">":
            op = "<" + op[1:]
        return rows[second], b, op, a
    return rows[first], a, op, b


def parse(source):
    # The first standalone 'in' must follow the first bound name. Splitting
    # backwards once also handles ']for' and names ending in 'for'.
    start = source.index("(") + 1
    boundary = source.index(" in ", start)
    head, first = source[start:boundary].rsplit(None, 1)
    formula = head[:-3].replace(" ", "")
    tail = source[boundary + 4:source.rindex(")")]
    words = tail.replace("]for", "] for").split()
    rows = {first: 0}
    if len(words) == 1:
        return (words[0],), (), _formula(formula, rows)
    names = [words[0]]
    edges = []
    end = len(words)
    words.append("for")
    i = 1
    while i < end:
        row = words[i + 1]
        table = words[i + 3]
        i += 4
        if words[i] == "if":
            stop = words.index("for", i + 1)
            test = "".join(words[i + 1:stop])
            edges.append(_comparison(test, row, rows))
            i = stop
        else:
            edges.append((0, 0, "*", 0))
        rows[row] = len(names)
        names.append(table)
    return tuple(names), tuple(edges), _formula(formula, rows)
