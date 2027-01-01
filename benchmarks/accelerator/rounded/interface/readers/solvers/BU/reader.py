"""Import-free subset of rounded sums with prechecked parameter names."""

_BOUND = 10**15
_INTERMEDIATE = 10**60

# Encode x**i * y**j as 4*(i+j)+j. Keys add under multiplication.
# Degrees up to three occupy exactly these slots. Higher ones start at 16.
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)


def _put(poly, key, value):
    # A large partial product sum can conservatively trigger fallback.
    if abs(value) > _INTERMEDIATE:
        raise ValueError
    if value:
        poly[key] = value
    else:
        poly.pop(key, None)


def _times(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            key = i + j
            if key >= 16:
                raise ValueError
            _put(out, key, out.get(key, 0) + a * b)
    return out


class _Reader:
    __slots__ = ("tokens", "pos", "params", "used", "line")

    def __init__(self, tokens, params):
        self.tokens = tokens
        self.pos = 2
        self.params = params
        self.used = {"n"}
        self.line = None

    def floor(self, numerator, divisor):
        if numerator.keys() - {0, 4} or len(divisor) != 1:
            raise ValueError
        a, b, d = numerator.get(4, 0), numerator.get(0, 0), divisor[0]
        if not 1 <= d <= _BOUND or abs(a) > _BOUND or abs(b) > _BOUND:
            raise ValueError
        if self.line is None:
            self.line = (a, b, d)
        else:
            p, q, r = self.line
            if a * r != p * d or b * r != q * d:
                raise ValueError
        return {5: 1}

    def expression(self, minimum=1):
        # Return a fresh polynomial, its tree height, and whether a floor
        # occurred syntactically, even if multiplied by zero or cancelled.
        tokens = self.tokens
        word = tokens[self.pos]
        self.pos += 1
        height, rounded = 1, False
        if word == "(":
            poly, height, rounded = self.expression()
            if tokens[self.pos] != ")":
                raise ValueError
            self.pos += 1
        elif word in ("+", "-"):
            # Unary signs bind more tightly than products but below powers.
            poly, height, rounded = self.expression(3)
            height += 1
            if word == "-":
                poly = {k: -v for k, v in poly.items()}
        elif word == "x":
            poly = {4: 1}
        else:
            if word.isdecimal():
                if len(word) > 16 or (len(word) > 1 and word[0] == "0"):
                    raise ValueError
                value = int(word)
            else:
                if word == "n" or not word[0].isalpha():
                    raise ValueError
                value = self.params[word]
                self.used.add(word)
            if abs(value) > _BOUND:
                raise ValueError
            poly = {0: value} if value else {}

        while True:
            op = tokens[self.pos]
            if op == "^":
                # Only an unparenthesized single literal. Chained powers
                # would associate to the right in Python, so leave them out.
                power = tokens[self.pos + 1]
                self.pos += 2
                if tokens[self.pos] == "^":
                    raise ValueError
                if power == "0":
                    poly = {0: 1}
                elif power == "2":
                    poly = _times(poly, poly)
                elif power == "3":
                    poly = _times(_times(poly, poly), poly)
                elif power != "1":
                    raise ValueError
                height += 1
                continue

            if op in ("*", "//"):
                precedence = 2
            elif op in ("+", "-"):
                precedence = 1
            else:
                break
            if precedence < minimum:
                break
            self.pos += 1
            rhs, other_height, other_rounded = self.expression(precedence + 1)
            height = max(height, other_height) + 1
            rounded = rounded or other_rounded
            if op == "//":
                if rounded:
                    raise ValueError
                poly = self.floor(poly, rhs)
                rounded = True
            elif op == "*":
                poly = _times(poly, rhs)
            else:
                sign = 1 if op == "+" else -1
                for key, value in rhs.items():
                    _put(poly, key, poly.get(key, 0) + sign * value)
        return poly, height, rounded


def read(source, params):
    """Return a checked rounded sum or None for the ordinary reader."""
    try:
        if not (1 <= len(source) <= 1024 and source.isascii() and source.isprintable()):
            return None
        if not 1 <= len(params) <= 64 or not 0 <= params["n"] <= _BOUND:
            return None
        if "//" not in source or "^" in source:
            return None
        # Preserve token boundaries. Mark ** before isolating single stars.
        words = (source.replace("**", " ^ ").replace("//", " // ")
                 .replace("*", " * ").replace("+", " + ").replace("-", " - ")
                 .replace("(", " ( ").replace(")", " ) ").split())
        # A stricter node budget counts parentheses in the body as well.
        if not 11 <= len(words) <= 201 or words[:2] != ["sum", "("]:
            return None
        if words[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]:
            return None
        reader = _Reader(words, params)
        terms, height, _ = reader.expression()
        if reader.pos != len(words) - 8 or height > 24 or reader.line is None:
            return None
        if len(reader.used) != len(params) or any(abs(v) > 10**6 for v in terms.values()):
            return None
        return params["n"], *reader.line, tuple(terms.get(k, 0) for k in _ORDER)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError):
        return None
