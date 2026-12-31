"""Read a valid single-line sum query without executing it."""


def _expression(text, rows):
    # The caller appends a final ')' to flush the outer frame.
    frames = []
    left = sign = factor = None
    pos = 0
    while True:
        token = text[pos]
        if token == "(":
            frames.append((left, sign, factor))
            left = sign = factor = None
            pos += 1
            continue
        if token == "-" or token.isdigit():
            end = pos + 1
            while text[end].isdigit():
                end += 1
            value = int(text[pos:end])
            pos = end
        else:
            bracket = text.find("[", pos)
            if bracket < 0 or text[bracket + 2] != "]":
                raise ValueError("expected a field")
            value = ("col", rows[text[pos:bracket]], ord(text[bracket + 1]) - 48)
            pos = bracket + 3

        # Finish the product before reducing a pending sum or difference.
        # A closed frame supplies the next factor of the surrounding frame.
        while True:
            if factor is not None:
                value = ("*", factor, value)
                factor = None
            op = text[pos]
            pos += 1
            if op == "*":
                factor = value
                break
            if left is not None:
                value = (sign, left, value)
            if op == "+" or op == "-":
                left, sign = value, op
                break
            if op != ")":
                raise ValueError("expected an arithmetic operator")
            if not frames:
                if pos != len(text):
                    raise ValueError("unbalanced parentheses")
                return value
            left, sign, factor = frames.pop()


def parse(source):
    """Return table names, parent-oriented comparisons and the arithmetic tree."""
    source = source.strip(" ")
    opening = source.find("(")
    if opening < 0 or source[:opening].rstrip() != "sum" or not source.endswith(")"):
        raise ValueError("expected a sum")

    # An isolated 'in' must introduce a table. A field name ending in
    # 'for' is harmless, even when a space precedes its bracket.
    pieces = source[opening + 1:-1].split(" in ")
    count = len(pieces) - 1
    if not 1 <= count <= 8:
        raise ValueError("expected one to eight tables")
    head, row = pieces[0].rsplit(None, 1)
    if not head.endswith("for"):
        raise ValueError("expected a loop")
    formula = head[:-3].replace(" ", "") + ")"
    if count == 1:
        return (pieces[1].strip(),), (), _expression(formula, {row: 0})
    rows = {}
    names = []
    edges = []
    for i in range(count):
        rows[row] = i
        clause = pieces[i + 1]
        if i + 1 < count:
            clause, row = clause.rsplit(None, 1)
            if not clause.endswith("for"):
                raise ValueError("expected a loop")
            clause = clause[:-3]
        where = clause.find(" if ")
        if where < 0:
            names.append(clause.strip())
            if i:
                edges.append((0, 0, "*", 0))
            continue

        names.append(clause[:where].strip())
        test = clause[where + 4:].replace(" ", "")
        bracket = test.find("[")
        start = bracket + 3
        stop = start + 1 + (test[start + 1] == "=")
        op = test[start:stop]
        p = rows[test[:bracket]]
        q = rows[test[stop:-3]]
        a = ord(test[bracket + 1]) - 48
        b = ord(test[-2]) - 48
        if p == i:
            p, q, a, b = q, p, b, a
            if op[0] == "<":
                op = ">" + op[1:]
            elif op[0] == ">":
                op = "<" + op[1:]
        if q != i or p >= i:
            raise ValueError("expected a comparison with an earlier row")
        edges.append((p, a, op, b))

    return tuple(names), tuple(edges), _expression(formula, rows)
