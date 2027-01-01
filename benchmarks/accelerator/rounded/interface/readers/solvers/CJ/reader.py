"""Read a rounded sum from bounded ASCII text and prechecked parameters."""

_BOUND = 10**15
_INTERMEDIATE = 10**60
# Encode x**i * y**j by 4*(i+j)+j. Multiplication adds the keys,
# and a key of 16 or more always exceeds the allowed total degree.
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)


def _add(terms, key, value):
    value += terms.get(key, 0)
    if abs(value) > _INTERMEDIATE:
        raise ValueError
    if value:
        terms[key] = value
    else:
        terms.pop(key, None)


def _multiply(left, right):
    terms = {}
    for i, v in left.items():
        for j, w in right.items():
            if i + j >= 16:
                raise ValueError
            # Also bound partial products before any later cancellation.
            _add(terms, i + j, v * w)
    return terms


def _floor(left, right, lines):
    if max(left, default=0) > 4 or len(right) != 1 or 0 not in right:
        raise ValueError
    a, b, d = left.get(4, 0), left.get(0, 0), right[0]
    if not 0 < d <= _BOUND or abs(a) > _BOUND or abs(b) > _BOUND:
        raise ValueError
    if lines:
        p, q, r = lines[0]
        if a*r != p*d or b*r != q*d:
            raise ValueError
    lines.append((a, b, d))
    return {5: 1}


def _expression(words, pos, minimum, params, used, lines):
    # Each call starts a new left operand. A floor in either operand
    # forbids another enclosing floor, even after multiplication by zero.
    before = len(lines)
    word = words[pos]
    pos += 1
    if word in ("+", "-"):
        left, depth, pos = _expression(words, pos, 3, params, used, lines)
        depth += 1
        if word == "-":
            left = {k: -v for k, v in left.items()}
    else:
        depth = 1
        if word == "(":
            left, depth, pos = _expression(words, pos, 1, params, used, lines)
            if words[pos] != ")":
                raise ValueError
            pos += 1
        elif word == "x":
            left = {4: 1}
        elif word.isdecimal():
            if len(word) > 16 or (len(word) > 1 and word[0] == "0"):
                raise ValueError
            value = int(word)
            if value > _BOUND:
                raise ValueError
            left = {0: value} if value else {}
        else:
            # The caller checks parameter names against its reserved set.
            if word == "n" or not word[0].isalpha() or not word.isidentifier():
                raise ValueError
            value = params[word]
            if type(value) is not int or abs(value) > _BOUND:
                raise ValueError
            used.add(word)
            left = {0: value} if value else {}

        # Exactly one literal exponent may follow the base. Parentheses
        # can wrap it, but a sign, a calculation or a power chain cannot.
        if words[pos] == "^":
            pos += 1
            if words[pos] == "(":
                start = pos
                while words[pos] == "(":
                    pos += 1
                power = words[pos]
                closing = pos - start
                for _ in range(closing):
                    pos += 1
                    if words[pos] != ")":
                        raise ValueError
            else:
                power = words[pos]
            if power == "0":
                left = {0: 1}
            elif power == "2":
                left = _multiply(left, left)
            elif power == "3":
                left = _multiply(_multiply(left, left), left)
            elif power != "1":
                raise ValueError
            pos += 1
            depth += 1

    while True:
        op = words[pos]
        if op in ("+", "-"):
            level = 1
        elif op in ("*", "//"):
            level = 2
        else:
            break
        if level < minimum:
            break
        right, height, pos = _expression(words, pos + 1, level + 1, params, used, lines)
        depth = max(depth, height) + 1
        if op == "//":
            if len(lines) != before:
                raise ValueError
            left = _floor(left, right, lines)
        elif op == "*":
            left = _multiply(left, right)
        else:
            for k, v in right.items():
                _add(left, k, v if op == "+" else -v)
    return left, depth, pos


def read(source, params):
    """Return the exact request or None for the ordinary reader."""
    if type(source) is not str or type(params) is not dict:
        return None
    if not 1 <= len(source) <= 1024 or not 1 <= len(params) <= 64:
        return None
    n = params.get("n")
    if type(n) is not int or not 0 <= n <= _BOUND:
        return None
    # Only literal spaces may split tokens. The marker for ** cannot
    # appear in the input. Replace paired operators before single ones.
    if not source.isascii() or not source.isprintable() or "^" in source or "//" not in source:
        return None
    words = (source.replace("**", " ^ ").replace("//", " // ")
             .replace("*", " * ").replace("+", " + ").replace("-", " - ")
             .replace("(", " ( ").replace(")", " ) ").split())
    # Count even grouping parentheses against the body node budget.
    if not 11 <= len(words) <= 201 or words[:2] != ["sum", "("]:
        return None
    if words[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]:
        return None
    used, lines = {"n"}, []
    try:
        terms, depth, end = _expression(words, 2, 1, params, used, lines)
    except (ValueError, KeyError, IndexError, RecursionError):
        return None
    if end != len(words) - 8 or depth > 24 or not lines or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in terms.values()):
        return None
    return n, *lines[0], tuple(terms.get(k, 0) for k in _ORDER)
