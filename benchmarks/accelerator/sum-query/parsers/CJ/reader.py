"""Read a valid single-line sum comprehension without executing its text."""


def _edge(test, child, indices):
    # Whitespace has gone, so the final subscript occupies three characters.
    bracket = test.index("[")
    left = test[:bracket]
    a = ord(test[bracket + 1]) - 48
    start = bracket + 3
    end = start + 1 + (test[start + 1] == "=")
    op = test[start:end]
    right = test[end:-3]
    b = ord(test[-2]) - 48
    if left == child:
        if op[0] == "<":
            op = ">" + op[1:]
        elif op[0] == ">":
            op = "<" + op[1:]
        return indices[right], b, op, a
    return indices[left], a, op, b


def _pratt(text, pos, floor, indices):
    token = text[pos]
    if token.isalpha():
        bracket = text.index("[", pos)
        left = ("col", indices[text[pos:bracket]], ord(text[bracket + 1]) - 48)
        pos = bracket + 3
    elif token == "(":
        left, pos = _pratt(text, pos + 1, 0, indices)
        if text[pos] != ")":
            raise ValueError("missing closing parenthesis")
        pos += 1
    elif token == "-":
        literal, pos = _pratt(text, pos + 1, 2, indices)
        if type(literal) is not int:
            raise ValueError("expected integer after minus")
        left = -literal
    elif token.isdigit():
        end = pos + 1
        while text[end].isdigit():
            end += 1
        left = int(text[pos:end])
        pos = end
    else:
        raise ValueError("expected a field, literal or parenthesized expression")

    # A right operand takes only operators tighter than its own operator.
    while floor < 2:
        op = text[pos]
        if op == "*":
            power = 2
        elif floor == 0 and op in "+-":
            power = 1
        else:
            break
        right, pos = _pratt(text, pos + 1, power, indices)
        left = (op, left, right)
    return left, pos


def parse(source):
    """Return table names, parent-first edges and the original arithmetic tree."""
    start = source.index("(") + 1
    cut = source.index("for ", start)
    # A suffix such as the one in 'xfor [0]' precedes a subscript.
    while source[cut - 1] not in " ])":
        after = cut + 4
        while source[after] == " ":
            after += 1
        if source[after] != "[":
            break
        cut = source.index("for ", after)

    # Postpone field binding until the following clauses give all row indices.
    # A new 'for' can touch the preceding predicate's final bracket.
    words = source[cut:source.rindex(")")].replace("]for ", "] for ").split()
    stop = len(words)
    words.append("for")
    # The first clause always declares one unfiltered variable.
    names = [words[3]]
    edges = []
    indices = {words[1]: 0}
    pos = 4
    while pos < stop:
        child = words[pos + 1]
        table = words[pos + 3]
        pos += 4
        if words[pos] == "if":
            first = pos + 1
            pos = words.index("for", first)
            test = words[first] if pos == first + 1 else "".join(words[first:pos])
            edges.append(_edge(test, child, indices))
        else:
            edges.append((0, 0, "*", 0))
        indices[child] = len(names)
        names.append(table)

    text = source[start:cut].replace(" ", "") + ")"
    expr, end = _pratt(text, 0, 0, indices)
    if end != len(text) - 1:
        raise ValueError("unexpected arithmetic token")
    return tuple(names), tuple(edges), expr
