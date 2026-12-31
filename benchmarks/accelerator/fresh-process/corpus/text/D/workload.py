"""Literal path references in a bounded Markdown link index."""

import re
from urllib.parse import quote_from_bytes


def _relative(source, target):
    origin = source.split("/")[:-1]
    parts = target.split("/")
    shared = 0
    for a, b in zip(origin, parts[:-1]):
        if a != b:
            break
        shared += 1
    return "/".join([".."] * (len(origin) - shared) + parts[shared:]).encode("utf-8")


def _extract(body, budget):
    # Preserve the destination text, including any anchors or titles.
    window = bytearray()
    for hit in re.finditer(rb"\]\(([^)\r\n]*)|\]:([^\r\n]*)", body):
        field = (hit[1] if hit[1] is not None else hit[2]).strip()
        target = field.removeprefix(b"<")
        if not target or target.startswith((b"/", b"\\", b"#")):
            continue
        if re.match(rb"[A-Za-z][A-Za-z0-9+.-]*:", target):
            continue
        if len(window) + len(field) + 1 > budget:
            continue
        window.extend(field)
        window.append(10)
        if budget - len(window) < 2:
            break
    return window


def build(docs):
    index = bytearray()
    requests = []
    for source, body, links in docs:
        if not body or not links:
            continue
        start = len(index)
        window = _extract(body, min(512, 131072 - start))
        if not window:
            continue
        limit = min(8, 1024 - len(requests))
        words = {}
        for linked in links:
            raw = _relative(source, docs[linked][0])
            if not 1 <= len(raw) <= 64 or b"\n" in raw or b"\r" in raw:
                continue
            words[raw] = None
            if len(words) == limit:
                break
            escaped = quote_from_bytes(raw).encode("ascii")
            if len(escaped) <= 64:
                words[escaped] = None
            if len(words) == limit:
                break
        if words:
            index.extend(window)
            requests.extend((start, len(index), word) for word in words)
            if len(requests) == 1024 or 131072 - len(index) < 2:
                break
    return bytes(index), tuple(requests)
