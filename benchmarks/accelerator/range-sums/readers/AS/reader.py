"""Read guaranteed-valid range sums into affine bounds and a syntax tree."""


def read(source, params):
    head, *clauses = source.split(" for ")
    values = params.copy()
    bounds = []
    for index, clause in enumerate(clauses):
        name, _, call = clause.split(None, 2)
        # Remove range( and the closing delimiters, including the final sum ).
        stop = call.replace(" ", "")[6:].rstrip(")")
        if not index and "+" not in stop:
            bounds.append((int(stop) if stop[0] <= "9" else values[stop],))
        else:
            row = [0] * (index + 1)
            for term in stop.split("+"):
                if term[0] <= "9":
                    if "*" in term:
                        k, var = term.split("*")
                        row[values[var][1] + 1] += int(k)
                    else:
                        row[0] += int(term)
                else:
                    value = values[term]
                    if type(value) is int:
                        row[0] += value
                    else:
                        row[value[1] + 1] += 1
            bounds.append(tuple(row))
        values[name] = ("var", index)

    # A synthetic close completes the outer expression. Each frame holds
    # the additive prefix, its pending sign and the current product prefix.
    text = head.replace(" ", "")[4:] + ")"
    frames = []
    left = sign = factor = None
    pos = 0
    while True:
        while text[pos] == "(":
            frames.append((left, sign, factor))
            left = sign = factor = None
            pos += 1

        # At an operand start a minus belongs to the literal. All interior
        # name or digit characters sort above every allowed delimiter.
        start = pos
        pos += 1
        while text[pos] >= "0":
            pos += 1
        word = text[start:pos]
        node = int(word) if word[0] <= "9" else values[word]

        while True:
            if factor is not None:
                node = ("*", factor, node)
            op = text[pos]
            pos += 1
            if op == "*":
                factor = node
                break
            if left is not None:
                node = (sign, left, node)
            if op != ")":
                left, sign, factor = node, op, None
                break
            if not frames:
                return tuple(bounds), node
            left, sign, factor = frames.pop()
