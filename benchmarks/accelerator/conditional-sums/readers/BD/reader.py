"""Read guaranteed-valid conditional sums into immutable expression trees."""


def _predicate(tokens, i, params):
    # For a*x*x + b*x + c OP 0 the names occupy slots 0, 6 and 10.
    # Comparison signs have been separated into individual characters.
    if tokens[i + 13] == "else":
        op = tokens[i + 11]
        resume = i + 14
    elif tokens[i + 14] == "else":
        op = tokens[i + 11] + tokens[i + 12]
        resume = i + 15
    else:
        # Extra grouping does not change the specified order of the names.
        flat = []
        resume = i
        while True:
            part = tokens[resume]
            resume += 1
            if part == "else":
                break
            if part == "0else":
                flat.append("0")
                break
            if part != "(" and part != ")":
                flat.append(part)
        tokens = flat
        i = 0
        op = "".join(flat[11:-1])
    return op, params[tokens[i]], params[tokens[i + 6]], params[tokens[i + 10]], resume


def _expression(tokens, i, params):
    # Consume one expression including its closing parenthesis or 'for'.
    left = product = None
    while True:
        word = tokens[i]
        i += 1
        negative = word == "-"
        if negative:
            word = tokens[i]
            i += 1
        if word == "(":
            value, i = _expression(tokens, i, params)
        elif word == "x":
            value = "x"
        elif word[0].isdigit():
            if not word.isdigit():
                # Some Python versions accept a keyword touching a number.
                size = 2 if word.endswith("if") else 3
                i -= 1
                tokens[i] = word[-size:]
                word = word[:-size]
            value = int(word)
        else:
            value = params[word]
        if negative:
            value = -value

        # Finish a product before applying the pending sum or difference.
        if product is not None:
            value = ("*", product, value)
        op = tokens[i]
        i += 1
        if op == "*":
            product = value
            continue
        if left is not None:
            value = (pending, left, value)
        if op == "+" or op == "-":
            left = value
            pending = op
            product = None
            continue
        if op == "if":
            cmp, a, b, c, i = _predicate(tokens, i, params)
            other, i = _expression(tokens, i, params)
            value = ("if", cmp, a, b, c, value, other)
        return value, i


def parse(source, params):
    tokens = (source.replace("(", " ( ").replace(")", " ) ")
              .replace("+", " + ").replace("-", " - ").replace("*", " * ")
              .replace("<", " < ").replace(">", " > ")
              .replace("=", " = ").replace("!", " ! ").split())
    expr, _ = _expression(tokens, 2, params)
    return params["n"], expr
