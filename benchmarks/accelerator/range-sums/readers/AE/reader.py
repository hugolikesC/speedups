"""Read guaranteed-valid range totals without importing a syntax framework."""


def _expression(text, symbols):
    atom = symbols.get(text)
    if atom is not None:
        return atom
    if text.isdecimal():
        return int(text)

    # Space only operators and parentheses. Names and literal digits stay
    # intact, including names containing fragments of the loop keywords.
    words = iter(text.replace("(", " ( ").replace(")", " ) ")
                 .replace("*", " * ").replace("+", " + ").replace("-", " - ").split())
    stack = []
    left = sign = factor = current = None
    for word in words:
        if word == "(":
            stack.append((left, sign, factor))
            left = sign = factor = None
        elif word == "*":
            factor, current = current, None
        elif word == "+" or (word == "-" and current is not None):
            left = current if sign is None else (sign, left, current)
            sign, current = word, None
        else:
            if word == ")":
                if sign is not None:
                    current = (sign, left, current)
                left, sign, factor = stack.pop()
            elif word == "-":
                current = -int(next(words))
            elif word.isdecimal():
                current = int(word)
            else:
                current = symbols[word]
            if factor is not None:
                current = ("*", factor, current)
                factor = None
    return current if sign is None else (sign, left, current)


def read(source, params):
    head, *clauses = source.split(" for ")
    symbols = params.copy()
    bounds = []
    for i, clause in enumerate(clauses):
        header, _, rest = clause.partition("(")
        name = header.split(None, 1)[0]
        stop = rest.partition(")")[0].replace(" ", "")
        row = [0] * (i + 1)
        for term in stop.split("+"):
            if "*" in term:
                scale, index = term.split("*")
                row[1 + symbols[index][1]] += int(scale)
            elif term.isdecimal():
                row[0] += int(term)
            else:
                value = symbols[term]
                if type(value) is int:
                    row[0] += value
                else:
                    row[1 + value[1]] += 1
        bounds.append(tuple(row))
        symbols[name] = ("var", i)

    text = head.partition("(")[2].strip()
    return tuple(bounds), _expression(text, symbols)
