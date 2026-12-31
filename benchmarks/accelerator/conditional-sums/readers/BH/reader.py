"""Read the restricted conditional sum grammar into immutable expression trees."""


def _grouped_test(words, start, params):
    # Grouping in a valid test cannot change the order of its three names.
    plain = []
    i = start
    while words[i] != "else":
        part = words[i]
        if part == "0else":
            plain.append("0")
            break
        if part != "(" and part != ")":
            plain.append(part)
        i += 1
    return ("".join(plain[11:-1]), params[plain[0]], params[plain[6]],
            params[plain[10]], i + 1)


def _read(words, i, params):
    """Read through one expression, leaving its closing token unconsumed."""
    total = product = sign = None
    while True:
        token = words[i]
        i += 1
        negative = token == "-"
        if negative:
            token = words[i]
            i += 1
        if token == "(":
            value, i = _read(words, i, params)
            i += 1
        elif token == "x":
            value = "x"
        elif token[0] <= "9":
            # Some Python versions tokenize adjacent digits and a keyword
            # separately. Restore the boundary in our private token list.
            if token[-1] > "9":
                cut = -2 if token.endswith("if") else -3
                i -= 1
                words[i] = token[cut:]
                token = token[:cut]
            value = int(token)
        else:
            value = params[token]
        if negative:
            value = -value

        # Fold a product first, then attach it to the additive chain.
        product = value if product is None else ("*", product, value)
        op = words[i]
        if op == "*":
            i += 1
            continue
        total = product if total is None else (sign, total, product)
        if op == "+" or op == "-":
            sign = op
            product = None
            i += 1
            continue

        if op == "if":
            # From 'if', the ungrouped a, b, c are 1, 7, 11 tokens away.
            # A two-character comparison contributes one extra token.
            if words[i + 14] == "else" or words[i + 15] == "else":
                a = params[words[i + 1]]
                b = params[words[i + 7]]
                c = params[words[i + 11]]
                relation = words[i + 12]
                if words[i + 13] == "=":
                    relation += "="
                    i += 16
                else:
                    i += 15
            else:
                relation, a, b, c, i = _grouped_test(words, i + 1, params)
            alternative, i = _read(words, i, params)
            total = ("if", relation, a, b, c, total, alternative)
        return total, i


def parse(source, params):
    # Splitting single characters keeps names such as "gift" and "tax_rate"
    # intact. Strict inequalities need no handling of '=' or '!'.
    text = source.replace("(", " ( ").replace(")", " ) ")
    text = text.replace("*", " * ").replace("+", " + ").replace("-", " - ")
    text = text.replace("<", " < ").replace(">", " > ")
    if "=" in text:
        text = text.replace("=", " = ").replace("!", " ! ")
    words = text.split()
    expr, _ = _read(words, 2, params)
    return params["n"], expr
