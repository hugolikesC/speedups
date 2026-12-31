"""Read the guaranteed conditional-sum grammar without executing source."""


def _conditional(words, pos, params, yes):
    # pos points to 'if'. In the fixed quadratic, names are at offsets
    # 1, 7 and 11 and the comparison starts at offset 12.
    j = pos + 12
    if words[j] in ("<", ">", "!", "="):
        a = params[words[pos + 1]]
        b = params[words[pos + 7]]
        c = params[words[pos + 11]]
    else:
        # Superfluous parentheses can move the coefficients. Only the
        # three parameter names in the predicate belong to params.
        values = []
        j = pos + 1
        while words[j] not in ("<", ">", "!", "="):
            if words[j] in params:
                values.append(params[words[j]])
            j += 1
        a, b, c = values

    op = words[j]
    j += 1
    if words[j] == "=":
        op += "="
        j += 1
    while words[j] == "(":
        j += 1
    # Some Python versions also tokenize a number touching a keyword.
    start = j + 1 if words[j] == "0else" else words.index("else", j + 1) + 1
    no, end = _expression(words, start, params)
    return ("if", op, a, b, c, yes, no), end


def _expression(words, pos, params):
    # A product stays open until the next token has lower precedence.
    total = product = None
    while True:
        word = words[pos]
        negative = word == "-"
        if negative:
            pos += 1
            word = words[pos]
        pos += 1
        if word == "(":
            value, pos = _expression(words, pos, params)
            pos += 1  # closing parenthesis
        elif word == "x":
            value = "x"
        elif word[0].isdigit():
            if word[-1] == "f" or word[-1] == "r":
                # A numeric token adjoining 'if' or 'for'. Split only in
                # this private list, leaving parameter names untouched.
                pos -= 1
                split = -2 if word[-1] == "f" else -3
                words[pos] = word[split:]
                word = word[:split]
            value = int(word)
        else:
            value = params[word]
        if negative:
            value = -value  # only a decimal literal can have this sign

        product = value if product is None else ("*", product, value)
        op = words[pos]
        if op == "*":
            pos += 1
            continue
        total = product if total is None else (additive, total, product)
        if op == "+" or op == "-":
            additive = op
            product = None
            pos += 1
            continue
        if op == "if":
            return _conditional(words, pos, params, total)
        return total, pos


def parse(source, params):
    """Return the bound and the full, unsimplified conditional expression."""
    # Operators cannot occur inside identifiers or decimal digits. Separate
    # them in string operations and let split handle ordinary whitespace.
    words = (
        source.replace("(", " ( ").replace(")", " ) ")
        .replace("+", " + ").replace("-", " - ").replace("*", " * ")
        .replace("<", " < ").replace(">", " > ")
        .replace("!", " ! ").replace("=", " = ").split()
    )
    expr, _ = _expression(words, words.index("sum") + 2, params)
    return params["n"], expr
