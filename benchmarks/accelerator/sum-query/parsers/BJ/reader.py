"""Read a trusted, restricted sum comprehension without executing it."""


def parse(source):
    text = source.strip(" ")
    opening = text.index("(")
    if text[:opening].rstrip(" ") != "sum" or text[-1] != ")":
        raise ValueError("expected an outer sum")

    # In arithmetic, a name ending in 'for' can only precede a subscript.
    # A real clause begins with 'for' followed by a space and a row name.
    start = opening + 1
    boundary = text.index("for ", start)
    while text[boundary - 1] not in " ])":
        following = boundary + 4
        while following < len(text) and text[following] == " ":
            following += 1
        if not text.startswith("[", following):
            break
        boundary = text.index("for ", following)

    # Later clauses follow a table name or a closing subscript bracket.
    tail = text[boundary + 4:-1].replace("]for ", "] for ")
    rows = {}
    names = []
    edges = []
    try:
        for i, clause in enumerate(tail.split(" for ")):
            words = clause.split(None, 4)
            row = words[0]
            if words[1] != "in":
                raise ValueError("expected in")
            names.append(words[2])
            if len(words) == 3:
                if i:
                    edges.append((0, 0, "*", 0))
            else:
                if not i or words[3] != "if":
                    raise ValueError("expected a child filter")
                test = words[4].replace(" ", "")
                bracket = test.index("[")
                middle = bracket + 3
                right = middle + 1 + (test[middle + 1] == "=")
                lhs = test[:bracket]
                rhs = test[right:-3]
                a = int(test[bracket + 1])
                b = int(test[-2])
                op = test[middle:right]
                if lhs == row:
                    lhs, rhs, a, b = rhs, lhs, b, a
                    if op[0] == "<":
                        op = ">" + op[1:]
                    elif op[0] == ">":
                        op = "<" + op[1:]
                if rhs != row or op not in ("<", ">", "<=", ">=", "==", "!="):
                    raise ValueError("expected a comparison with the new row")
                edges.append((rows[lhs], a, op, b))
            rows[row] = i

        # At each nesting level hold a sum awaiting its right term, and
        # optionally a product awaiting its next factor. The final ')' flushes both.
        formula = text[start:boundary].replace(" ", "") + ")"
        stack = []
        left = sign = product = None
        pos = 0
        while True:
            char = formula[pos]
            if char == "(":
                stack.append((left, sign, product))
                left = sign = product = None
                pos += 1
                continue
            if char == "-" or char.isdigit():
                end = pos + 1
                while formula[end].isdigit():
                    end += 1
                value = int(formula[pos:end])
                pos = end
            else:
                bracket = formula.index("[", pos)
                value = ("col", rows[formula[pos:bracket]], int(formula[bracket + 1]))
                pos = bracket + 3

            while True:
                if product is not None:
                    value = ("*", product, value)
                op = formula[pos]
                pos += 1
                if op == "*":
                    product = value
                    break
                if left is not None:
                    value = (sign, left, value)
                if op == "+" or op == "-":
                    left, sign, product = value, op, None
                    break
                if op != ")":
                    raise ValueError("expected an arithmetic operator")
                if not stack:
                    if pos != len(formula):
                        raise ValueError("unexpected closing parenthesis")
                    return tuple(names), tuple(edges), value
                left, sign, product = stack.pop()
    except (IndexError, KeyError) as exc:
        raise ValueError("incomplete query or unknown row") from exc
