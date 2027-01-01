"""Read a sum over range(n) with a bounded integer expression parser.

The caller prechecks parameter names and types. Parenthesized exponents,
extra grouping around the generator and deep nesting use the full reader.
"""

_TAIL = " for x in range(n))"
_LIMIT = 10**15
_INTERMEDIATE = 10**60

# A monomial has key 4 * total_degree + y_degree. Multiplication adds
# keys and any sum above 15 necessarily exceeds the allowed degree.
_KEYS = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)


def _body(source):
    if source.startswith("sum(") and source.endswith(_TAIL):
        return source[4:-len(_TAIL)]
    # Only vary whitespace. Preserve the separators between words.
    if not source.startswith("sum"):
        raise ValueError
    text = source[3:].lstrip(" ")
    if not text.startswith("("):
        raise ValueError
    text = text[1:]
    for token in (")", ")", "n", "(", "range", "in", "x", "for"):
        if not text.endswith(token):
            raise ValueError
        text = text[:-len(token)]
        if token in ("range", "in", "x", "for") and not text.endswith(" "):
            raise ValueError
        text = text.rstrip(" ")
    return text


def _multiply(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            k = i + j
            if k > 15:
                raise ValueError
            out[k] = out.get(k, 0) + a * b
    for k in tuple(out):
        if not out[k]:
            del out[k]
        elif abs(out[k]) > _INTERMEDIATE:
            raise ValueError
    return out


class _Body:
    def __init__(self, source, params):
        # Keep a sentinel close parenthesis. The caller checks its position.
        self.text = _body(source) + ")"
        self.params = params
        self.used = {"n"}
        self.line = None
        self.floors = 0
        self.nodes = 0

    def floor(self, top, bottom):
        if not top.keys() <= {0, 4} or len(bottom) != 1:
            raise ValueError
        a, b, d = top.get(4, 0), top.get(0, 0), bottom.get(0, 0)
        if not (0 < d <= _LIMIT and abs(a) <= _LIMIT and abs(b) <= _LIMIT):
            raise ValueError
        if self.line is None:
            self.line = a, b, d
        else:
            p, q, r = self.line
            if a * r != p * d or b * r != q * d:
                raise ValueError
        self.floors += 1
        return {5: 1}

    def expression(self, i, minimum, level):
        # The parse stack includes grouping. Track the actual tree height
        # separately because a left-associated chain grows without recursion.
        if level > 48 or self.nodes > 191:
            raise ValueError
        text = self.text
        before = self.floors
        while text[i] == " ":
            i += 1
        ch = text[i]
        height = 1
        self.nodes += 1
        if ch == "(":
            self.nodes -= 1
            left, height, i = self.expression(i + 1, 1, level + 1)
            if text[i] != ")":
                raise ValueError
            i += 1
        elif ch in "+-":
            left, height, i = self.expression(i + 1, 3, level + 1)
            height += 1
            if ch == "-":
                left = {k: -v for k, v in left.items()}
        elif ch.isalpha():
            start = i
            i += 1
            while text[i].isalnum() or text[i] == "_":
                i += 1
            name = text[start:i]
            if name == "x":
                left = {4: 1}
            else:
                if name in ("n", "sum", "range"):
                    raise ValueError
                value = self.params[name]
                if abs(value) > _LIMIT:
                    raise ValueError
                self.used.add(name)
                left = {0: value} if value else {}
        elif ch.isdigit():
            start = i
            i += 1
            while text[i].isdigit():
                i += 1
            if i - start > 16 or (ch == "0" and i > start + 1):
                raise ValueError
            value = int(text[start:i])
            if value > _LIMIT:
                raise ValueError
            left = {0: value} if value else {}
        else:
            raise ValueError

        while True:
            while text[i] == " ":
                i += 1
            op = text[i]
            if op == ")":
                break
            if op == "*" and text[i + 1] == "*":
                # A single literal is the entire right operand. A second
                # power here would associate to the right in Python.
                i += 2
                while text[i] == " ":
                    i += 1
                if text[i] not in "0123":
                    raise ValueError
                power = int(text[i])
                i += 1
                while text[i] == " ":
                    i += 1
                if text.startswith("**", i):
                    raise ValueError
                self.nodes += 2
                height += 1
                if not power:
                    left = {0: 1}
                elif power >= 2:
                    square = _multiply(left, left)
                    left = square if power == 2 else _multiply(square, left)
                continue
            if op in "+-":
                priority = 1
            elif op == "*" or (op == "/" and text[i + 1] == "/"):
                priority = 2
            else:
                raise ValueError
            if priority < minimum:
                break
            self.nodes += 1
            i += 2 if op == "/" else 1
            right, h, i = self.expression(i, priority + 1, level + 1)
            height = 1 + max(height, h)
            if op == "/":
                # Count even floors erased by cancellation or a zero power.
                if before != self.floors:
                    raise ValueError
                left = self.floor(left, right)
            elif op == "*":
                left = _multiply(left, right)
            else:
                sign = 1 if op == "+" else -1
                for k, v in right.items():
                    value = left.get(k, 0) + sign * v
                    if abs(value) > _INTERMEDIATE:
                        raise ValueError
                    if value:
                        left[k] = value
                    else:
                        del left[k]
        if height > 24 or self.nodes > 191:
            raise ValueError
        return left, height, i


def read(source, params):
    """Return the exact rounded arguments or defer to the ordinary reader."""
    try:
        if not (1 <= len(source) <= 1024 and source.isascii()
                and 1 <= len(params) <= 64 and 0 <= params["n"] <= _LIMIT):
            return None
        parser = _Body(source.strip(" "), params)
        result, _, end = parser.expression(0, 1, 1)
        if (end != len(parser.text) - 1 or parser.line is None
                or len(parser.used) != len(params)):
            return None
        if any(abs(v) > 10**6 for v in result.values()):
            return None
        return params["n"], *parser.line, tuple(result.get(k, 0) for k in _KEYS)
    except (KeyError, IndexError, ValueError, TypeError, RecursionError, AttributeError):
        return None
