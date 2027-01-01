"""Read guaranteed-valid integer range totals without evaluating them."""


def _tree(text, symbols):
    # One closing delimiter finishes the implicit outer expression.
    text += ")"
    pos = 0
    groups = []
    left = op = product = None
    while True:
        while text[pos] == "(":
            groups.append((left, op, product))
            left = op = product = None
            pos += 1

        # An operand may start with a minus. After its first character,
        # every legal name or digit character sorts above every delimiter.
        end = pos + 1
        while text[end] >= "0":
            end += 1
        word = text[pos:end]
        value = symbols.get(word)
        if value is None:
            value = int(word)
        pos = end

        while True:
            if product is not None:
                value = ("*", product, value)
            token = text[pos]
            pos += 1
            if token == "*":
                product = value
                break

            # A completed product can now join the previous additive prefix.
            if op is not None:
                value = (op, left, value)
            if token != ")":
                left, op, product = value, token, None
                break
            if not groups:
                return value
            left, op, product = groups.pop()


def read(source, params):
    # Mark whole keywords before compacting spaces. A newline cannot occur
    # in a legal source. Strip the outer sum( and its final parenthesis.
    compact = source.replace(" for ", "\n").replace(" ", "")
    body, *clauses = compact[4:-1].split("\n")
    symbols = params.copy()
    bounds = []
    for index, clause in enumerate(clauses):
        # The only opening parenthesis in a clause belongs to range.
        name, stop = clause[:-1].split("inrange(")
        row = [0] * (index + 1)
        for term in stop.split("+"):
            if "*" in term:
                factor, variable = term.split("*")
                row[symbols[variable][1] + 1] += int(factor)
            else:
                value = symbols.get(term)
                if value is None:
                    row[0] += int(term)
                elif type(value) is int:
                    row[0] += value
                else:
                    row[value[1] + 1] += 1
        bounds.append(tuple(row))
        symbols[name] = ("var", index)
    return tuple(bounds), _tree(body, symbols)
