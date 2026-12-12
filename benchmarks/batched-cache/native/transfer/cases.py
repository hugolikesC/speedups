"""Two service-style batches from pinned public guides and Python source."""

from hashlib import sha256
from html import escape
from io import StringIO
from keyword import iskeyword
from pathlib import Path
import re
from tokenize import NAME, generate_tokens
from types import MappingProxyType


ROOT = Path(__file__).resolve().parents[4]
PINS = {
    "docs/flight.md": "f96a1a8e20c2079945f53ff5b87149158244adf52e246a66c68539e3dfe7f5f8",
    "docs/intervals.md": "9cce94d3aef36da36c0d789781ccd04421e7838cd5690734d068ec3ec00b2580",
    "docs/ranges.md": "08ca812e0d3d2a8cc4c1036a2380f1f538360debe1d584df61db1b3b09fd3174",
    "speedups/flight.py": "af24d38475dfefcd1fbc88af542675c6bc5f31e8c152fdbca2fe3dad52ba3c61",
    "speedups/intervals.py": "9714e4d449be91281b2a3566956dc016bfb5629323ee73deeb6510d955f0a402",
    "speedups/queries.py": "c59f14278d2a730d96258866e09d63a3099dde61443be33a4433dd2955439762",
    "tests/test_flight.py": "c7b21c344d0a60869e9567dd075af13fc39643ff4acbf75561f73105fe1061ef",
    "tests/test_intervals.py": "6f84332ec4d5b589ca5dd908c176754c53cee6ed9641697e503315be2bc49902",
    "tests/test_queries.py": "21d4facdfe07afd68765ab732524ca17cf5240538873543cd2f705ad04debc42",
}


def _read(path):
    data = (ROOT / path).read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != PINS[path]:
        raise ValueError(f"Changed input {path}")
    return data.decode("utf-8")


def _order(seed, groups):
    # Change the visit order without shuffling requests within a view.
    return sorted(groups, key=lambda name: sha256(f"{seed}/{name}".encode()).digest())


def _fresh(key):
    # Request strings need not be the same objects used to build the index.
    return (" " + key)[1:]


def _guides(seed, sources):
    words = re.compile(r"[a-z][a-z0-9_]{2,}")
    views, corpus = {}, []
    for path, raw in sources.items():
        if not path.endswith(".md"):
            continue
        body = raw.partition("\n## Interpret the measurements")[0]
        body = body.partition("\n## Reproduce the comparison")[0]
        sections = re.split(r"(?m)^## ", body)
        corpus.append(" " + " ".join(words.findall(body.lower())) + " ")
        for j, section in enumerate(sections):
            # A glossary lists each term once, in first-mention order.
            keys = dict.fromkeys(words.findall(section.lower()))
            views[f"{path}#{j}"] = [_fresh(word) for word in keys]

    texts = tuple(corpus)

    def links(word):
        needle = " " + word + " "
        mask = 0
        for i, text in enumerate(texts):
            if needle in text:
                mask |= 1 << i
        return mask

    return "transfer-doc-links", links, [views[k] for k in _order(seed, views)]


def _names(seed, sources):
    visits, first, counts = {}, {}, {}
    for path, raw in sources.items():
        if not path.endswith(".py"):
            continue
        rows = [[] for _ in range((len(raw.splitlines())+15)//16)]
        for token in generate_tokens(StringIO(raw).readline):
            key = token.string
            if token.type != NAME or iskeyword(key):
                continue
            line, col = token.start
            if key not in first:
                left, right = token.line[:col], token.line[token.end[1]:]
                first[key] = path, line, left, right.rstrip()
            counts[key] = counts.get(key, 0)+1
            rows[(line-1)//16].append(_fresh(key))
        visits[path] = [row for row in rows if row]
    index = MappingProxyType({k: (*v, counts[k]) for k, v in first.items()})

    def snippet(name):
        match = index.get(name)
        if match is None:
            return ""
        path, line, left, right, count = match
        return (f'<a href="{path}#L{line}" data-count="{count}">'
                f'<code>{escape(left)}<mark>{escape(name)}</mark>{escape(right)}</code></a>')

    batches = [row for path in _order(seed, visits) for row in visits[path]]
    return "transfer-name-snippets", snippet, batches


def cases(seed):
    """Yield (name, pure evaluator, list of request lists) for each stream."""
    sources = {path: _read(path) for path in PINS}
    yield _guides(seed, sources)
    yield _names(seed, sources)
