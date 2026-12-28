"""Four matching strategies and a full, value-based match contract."""

from hashlib import sha256
import re

METHODS = ("Direct", "Find", "Screen", "Guarded")
STAGES = ("cold", "compiled")
LINK = ("](", "!", r"([^#()\s]*)(?:#[^)]*)?\)")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def reference(marker, unless, suffix):
    left, right = (b"(?<!", b")") if type(marker) is bytes else ("(?<!", ")")
    return re.compile(left + re.escape(unless) + right + re.escape(marker) + suffix)


def by_find(marker, unless, pattern):
    match = pattern.match

    def matches(doc):
        find, ends = doc.find, doc.endswith
        i = find(marker)
        while i >= 0:
            if not ends(unless, 0, i):
                found = match(doc, i)
                if found is not None:
                    yield found
                    i = find(marker, found.end())
                    continue
            # Neither a rejected guard nor a failing suffix consumes any text.
            i = find(marker, i+1)
    return matches


def screened(marker, unless, pattern):
    blocked = unless + marker
    search, finditer = pattern.search, pattern.finditer

    def retry(doc):
        ends = doc.endswith
        found = search(doc)
        while found is not None:
            i = found.start()
            if ends(unless, 0, i):
                found = search(doc, i+1)
            else:
                yield found
                found = search(doc, found.end())

    def matches(doc):
        return retry(doc) if blocked in doc else finditer(doc)
    return matches


def build(method, spec, guarded):
    marker, unless, suffix = spec
    if method == "Direct":
        return reference(*spec).finditer
    if method == "Guarded":
        return guarded(*spec).finditer
    pattern = re.compile(re.escape(marker) + suffix)
    if method == "Find":
        return by_find(marker, unless, pattern)
    need(method == "Screen", "unknown method")
    return screened(marker, unless, pattern)


def collect(scan, documents):
    return tuple(tuple(scan(doc)) for doc in documents)


def signature(match):
    return (match.regs, match.group(), match.groups(), tuple(match.groupdict().items()),
            tuple(match.re.groupindex.items()), match.lastindex, match.lastgroup)


def inspect(replies, documents, expected):
    need(len(replies) == len(documents) == len(expected), "document count")
    for n, (row, doc, oracle) in enumerate(zip(replies, documents, expected)):
        need(len(row) == len(oracle), f"match count in document {n}")
        for j, (actual, good) in enumerate(zip(row, oracle)):
            if actual.string is not doc or signature(actual) != good:
                raise ValueError(f"document {n}, match {j}")


def stamp(value):
    """Content identity for nested tuples with explicit scalar types and lengths."""
    h = sha256()

    def visit(v):
        if type(v) is tuple:
            h.update(b"(" + len(v).to_bytes(8, "big"))
            for item in v:
                visit(item)
        elif v is None:
            h.update(b"N")
        elif type(v) is int:
            h.update(b"I" + v.to_bytes(8, "big", signed=True))
        else:
            need(type(v) in (str, bytes), "unsupported scalar")
            if type(v) is str:
                data, tag = v.encode("utf-8", "surrogatepass"), b"S"
            else:
                data, tag = v, b"B"
            h.update(tag + len(data).to_bytes(8, "big"))
            h.update(data)

    visit(value)
    return h.hexdigest()
