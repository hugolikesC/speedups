"""Literal markup checks in heading lines and the sections they introduce."""

import re


_MARKER = re.compile(
    rb"^ {0,3}(#{1,6}(?=[ \t\r\n]|\Z)|`{3,}|~{3,})([^\n]*)(?:\n|\Z)",
    re.MULTILINE,
)
_INLINE = (b"`", b"**", b"](")
_BODY = _INLINE + (b"```", b"~~~")


def _sections(text):
    """Yield section start, body start and exclusive end in source bytes."""
    fence = b""
    start = None
    for marker in _MARKER.finditer(text):
        token, rest = marker.groups()
        if fence:
            if token.startswith(fence) and not rest.strip(b" \t\r"):
                fence = b""
        elif token.startswith(b"#"):
            if start is not None:
                yield start, body, marker.start()
            start, body = marker.span()
        elif token.startswith(b"~") or b"`" not in rest:
            fence = token

    if start is None:
        yield 0, 0, len(text)
    else:
        yield start, body, len(text)


def _priority(docs):
    # Count each referring file once, regardless of repeated links.
    incoming = [0] * len(docs)
    last = [-1] * len(docs)
    for src, (_, _, links) in enumerate(docs):
        for dest in links:
            if dest != src and last[dest] != src:
                incoming[dest] += 1
                last[dest] = src
    nonempty = (i for i, (_, text, _) in enumerate(docs) if text)
    return sorted(nonempty, key=lambda i: (-incoming[i], docs[i][0], i))[:128]


def build(docs):
    chunks = []
    queries = []
    offset = 0
    for i in _priority(docs):
        text = docs[i][1]
        start, body, end = max(_sections(text), key=lambda s: s[2] - s[1])
        stop = min(start + 1024, end)
        # A clipped prefix must finish before any partial UTF-8 character.
        while stop < end and stop > start and (text[stop] & 0xC0) == 0x80:
            stop -= 1
        chunks.append(text[start:stop])
        split = offset + min(body, stop) - start
        right = offset + stop - start
        if offset < split:
            queries.extend((offset, split, token) for token in _INLINE)
        if split < right:
            queries.extend((split, right, token) for token in _BODY)
        offset = right
    return b"".join(chunks), tuple(queries)
