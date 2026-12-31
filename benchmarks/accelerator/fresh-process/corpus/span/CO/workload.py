"""Byte lengths of physical lines in documentation pages and their sections."""

from collections import deque
from itertools import islice
import re


def _lines(content):
    start = 0
    for end in re.finditer(rb"\r\n?|\n", content):
        yield content[start:end.start()]
        start = end.end()
    if start < len(content):
        yield content[start:]


def _bodies(lines, base):
    """Keep heading order while closing sections at the next peer or ancestor."""
    bodies = []
    stack = []
    fence = b""
    for i, line in enumerate(lines, base):
        marker = re.match(rb" {0,3}(`{3,}|~{3,})", line)
        if marker:
            run = marker[1]
            rest = line[marker.end():]
            if fence:
                if run.startswith(fence) and not rest.strip(b" \t"):
                    fence = b""
            elif run.startswith(b"~") or b"`" not in rest:
                fence = run
            continue
        if fence:
            continue
        heading = re.match(rb" {0,3}(#{1,6})(?=[ \t]|$)", line)
        if heading:
            level = len(heading[1])
            while stack and stack[-1][0] >= level:
                _, index = stack.pop()
                bodies[index] = (bodies[index][0], i)
            stack.append((level, len(bodies)))
            bodies.append((i + 1, base + len(lines)))
    return tuple(bodies)


def build(docs):
    """Prioritize pages linked by many distinct other documents."""
    incoming = [0] * len(docs)
    for source, (_, _, links) in enumerate(docs):
        for target in dict.fromkeys(links):
            if source != target:
                incoming[target] += 1
    order = sorted(range(len(docs)), key=lambda i: (-incoming[i], docs[i][0]))
    values = []
    requests = []
    sections = deque()
    # Reserve at least half the request budget for section bodies.
    for i in order[:512]:
        base = len(values)
        if base == 65_535:
            break
        limit = min(4096, 65_535 - base)
        lines = tuple(islice(_lines(docs[i][1]), limit))
        values.extend(min(len(line), 2**31 - 1) for line in lines)
        requests.append((base, len(values)))
        bodies = _bodies(lines, base)
        if bodies:
            sections.append(iter(bodies))

    # Give each selected page one turn before its next section.
    while sections and len(requests) < 1024:
        page = sections.popleft()
        body = next(page, None)
        if body is not None:
            requests.append(body)
            sections.append(page)
    return tuple(values), tuple(requests)
