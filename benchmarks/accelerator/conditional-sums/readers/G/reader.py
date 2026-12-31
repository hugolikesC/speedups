"""Read the restricted conditional sum without executing the expression."""


def parse(source, params):
    # The only punctuation consists of parentheses and operator characters.
    # Preserve whitespace between identifiers and split adjacent punctuation.
    source = (source.replace("(", " ( ").replace(")", " ) ")
              .replace("+", " + ").replace("-", " - ").replace("*", " * ")
              .replace("<", " < ").replace(">", " > ")
              .replace("=", " = ").replace("!", " ! "))
    tokens = source.split()
    # Some Python versions also accept a decimal touching a following keyword.
    if "0else" in source:
        tokens = [part for t in tokens
                  for part in (("0", "else") if t == "0else" else (t,))]
    # Skip sum and its opening parenthesis. The first unconsumed word is for.
    expr, _ = _read(tokens, 2, params, 0)
    return params["n"], expr


def _read(tokens, i, params, floor):
    """Return the expression above a binding power and the next token index."""
    word = tokens[i]
    i += 1
    if word == "x":
        left = "x"
    elif word == "(":
        left, i = _read(tokens, i, params, 0)
        i += 1
    elif word == "-":
        # Only signed decimal leaves can start with a minus.
        value, i = _read(tokens, i, params, 3)
        left = -value
    elif word[0].isdigit():
        if not word[-1].isdigit():
            split = -2 if word.endswith("if") else -3
            i -= 1
            word, tokens[i] = word[:split], word[split:]
        left = int(word)
    else:
        left = params[word]

    while floor < 3:
        op = tokens[i]
        if op == "*":
            power = 3
        elif floor < 2 and op in ("+", "-"):
            power = 2
        elif floor == 0 and op == "if":
            start = i + 1
            end = tokens.index("else", start)
            test = tokens
            # A bare test takes 13 tokens, or 14 with a two-character sign.
            # Any redundant pair of parentheses adds at least two tokens.
            if end - start > 14:
                test = [t for t in tokens[start:end] if t not in ("(", ")")]
                start = 0
            a = params[test[start]]
            b = params[test[start + 6]]
            c = params[test[start + 10]]
            sign = test[start + 11]
            if test[start + 12] == "=":
                sign += "="
            other, i = _read(tokens, end + 1, params, 0)
            return ("if", sign, a, b, c, left, other), i
        else:
            break
        right, i = _read(tokens, i + 1, params, power)
        left = (op, left, right)
    return left, i
