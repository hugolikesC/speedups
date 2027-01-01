"""Small reader for rounded polynomial sums with prechecked parameter names.

The body budget includes parentheses. Powers take a single bare digit.
Capitalized names with lowercase letters and products with oversized
partial coefficients go through the ordinary reader.
"""

_BOUND = 10**15
_LIMIT = 10**60
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "@": 2}

# Index x**i * y**j by 4*(i+j)+j. Products add indices and every
# monomial above degree three has index at least 16.
_KEYS = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)


def _add(poly, key, amount):
    new = poly.get(key, 0) + amount
    if abs(new) > _LIMIT:
        raise ValueError
    if new:
        poly[key] = new
    else:
        poly.pop(key, None)


def _multiply(left, right):
    result = {}
    for i, a in left.items():
        for j, b in right.items():
            key = i + j
            if key >= 16:
                raise ValueError
            _add(result, key, a * b)
    return result


def _line(numerator, divisor, lines):
    if any(key not in (0, 4) for key in numerator) or len(divisor) != 1:
        raise ValueError
    a, b, d = numerator.get(4, 0), numerator.get(0, 0), divisor.get(0, 0)
    if not (1 <= d <= _BOUND and abs(a) <= _BOUND and abs(b) <= _BOUND):
        raise ValueError
    if lines:
        slope, offset, scale = lines[0]
        if a * scale != slope * d or b * scale != offset * d:
            raise ValueError
    lines.append((a, b, d))
    return {5: 1}


def _atom(token, params, used):
    if token == "x":
        return {4: 1}
    if token.isdecimal():
        if len(token) > 16 or (len(token) > 1 and token[0] == "0"):
            raise ValueError
        value = int(token)
    else:
        if not token[0].isalpha() or not token.isidentifier():
            raise ValueError
        # Keep Python keywords and built-in names out of the arithmetic
        # namespace without loading a module or inspecting the interpreter.
        if (token[0].isupper() and not token.isupper()) or token in {
            "n", "and", "as", "assert",
            "async", "await", "break", "class", "continue", "def", "del", "elif",
            "else", "except", "finally", "for", "from", "global", "if", "import",
            "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise",
            "return", "try", "while", "with", "yield",
            "abs", "aiter", "all", "anext", "any", "ascii", "bin", "bool",
            "breakpoint", "bytearray", "bytes", "callable", "chr", "classmethod",
            "compile", "complex", "copyright", "credits", "delattr", "dict",
            "dir", "divmod", "enumerate", "eval", "exec", "exit", "filter",
            "float", "format", "frozenset", "getattr", "globals", "hasattr",
            "hash", "help", "hex", "id", "input", "int", "isinstance",
            "issubclass", "iter", "len", "license", "list", "locals", "map",
            "max", "memoryview", "min", "next", "object", "oct", "open",
            "ord", "pow", "print", "property", "quit", "range", "repr",
            "reversed", "round", "set", "setattr", "slice", "sorted",
            "staticmethod", "str", "sum", "super", "tuple", "type", "vars", "zip",
        }:
            raise ValueError
        value = params[token]
        used.add(token)
    if type(value) is not int or abs(value) > _BOUND:
        raise ValueError
    return {0: value} if value else {}


def _expr(words, pos, level, params, used, lines):
    # Track floor occurrences separately from polynomial cancellation.
    # Even a floor raised to zero is forbidden inside another floor.
    before = len(lines)
    token = words[pos]
    pos += 1
    if token in ("+", "-"):
        pos, left, depth = _expr(words, pos, 2, params, used, lines)
        depth += 1
        if token == "-":
            left = {key: -v for key, v in left.items()}
    else:
        if token == "(":
            pos, left, depth = _expr(words, pos, 0, params, used, lines)
            if words[pos] != ")":
                raise ValueError
            pos += 1
        else:
            left = _atom(token, params, used)
            depth = 1

        # Power binds inside a leading unary sign. A second ungrouped
        # power would change the exponent, so leave it unconsumed.
        if words[pos] == "^":
            exponent = words[pos + 1]
            if exponent == "0":
                left = {0: 1}
            elif exponent == "2":
                left = _multiply(left, left)
            elif exponent == "3":
                left = _multiply(_multiply(left, left), left)
            elif exponent != "1":
                raise ValueError
            pos += 2
            depth += 1

    while (rank := _PRECEDENCE.get(words[pos], 0)) > level:
        op = words[pos]
        pos, right, other = _expr(words, pos + 1, rank, params, used, lines)
        depth = 1 + max(depth, other)
        if op == "@":
            if len(lines) != before:
                raise ValueError
            left = _line(left, right, lines)
        elif op == "*":
            left = _multiply(left, right)
        else:
            sign = 1 if op == "+" else -1
            for key, value in right.items():
                _add(left, key, sign * value)
    if depth > 24:
        raise ValueError
    return pos, left, depth


def read(source, params):
    if type(source) is not str or type(params) is not dict:
        return None
    if not 1 <= len(source) <= 1024 or not source.isascii() or not source.isprintable():
        return None
    n = params.get("n")
    if len(params) > 64 or type(n) is not int or not 0 <= n <= _BOUND:
        return None

    # Introduce markers only for adjacent operator pairs. Splitting after
    # this pass keeps separate identifiers, digits and operators separate.
    if "@" in source or "^" in source:
        return None
    text = source.replace("//", " @ ").replace("**", " ^ ")
    if "/" in text or "@" not in text:
        return None
    for char in "()+-*":
        text = text.replace(char, " " + char + " ")
    words = text.split()
    if not 11 <= len(words) <= 201 or words[:2] != ["sum", "("]:
        return None
    if words[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]:
        return None

    used, lines = {"n"}, []
    try:
        end, terms, _ = _expr(words, 2, 0, params, used, lines)
    except (ValueError, KeyError, IndexError, RecursionError):
        return None
    if end != len(words) - 8 or not lines or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in terms.values()):
        return None
    return n, *lines[0], tuple(terms.get(key, 0) for key in _KEYS)
