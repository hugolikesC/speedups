"""Paragraph length and word load reports for a documentation collection."""

import re
from collections import deque
from itertools import groupby
from operator import itemgetter


def _paragraphs(content):
    """Yield a section number and one size record per prose block."""
    section = length = words = 0
    fence = ""
    # Decode one line at a time. The final empty match flushes the last block.
    for match in re.finditer(rb"[^\r\n]*(?:\r\n?|\n|\Z)", content):
        line = match.group().decode("utf-8")
        if match.start() == 0:
            line = line.removeprefix("\ufeff")
        line = line.strip()
        if fence:
            if line.startswith(fence) and not line.strip(fence[0]):
                fence = ""
            continue

        opening = re.match(r"`{3,}|~{3,}", line)
        heading = re.match(r"#{1,6}(?:\s|$)", line)
        if line and not opening and not heading:
            length += len(line) + (1 if length else 0)
            words += len(line.split())
            continue

        if length:
            yield section, (min(length, 2147483646), min(words, 2147483647))
            length = words = 0
        if heading:
            section += 1
        if opening:
            fence = opening[0]


def build(docs):
    """Return paragraph rows and half-open positional and character ranges."""
    incoming = [0] * len(docs)
    for source, (_, _, links) in enumerate(docs):
        for target in dict.fromkeys(links):
            if target != source:
                incoming[target] += 1
    priority = sorted(range(len(docs)), key=lambda i: (-incoming[i], docs[i][0]))

    # Allocate prefixes fairly. Incoming links break ties in the last round.
    pieces = [[] for _ in docs]
    active = deque((i, _paragraphs(docs[i][1])) for i in priority)
    remaining = 64000
    while active and remaining:
        i, blocks = active.popleft()
        block = next(blocks, None)
        if block is not None:
            pieces[i].append(block)
            active.append((i, blocks))
            remaining -= 1

    directories = [path.rpartition("/")[0] for path, _, _ in docs]
    folders = {}
    pages = {}
    sections = {}
    rows = []
    for i in sorted(range(len(docs)), key=lambda i: (directories[i], docs[i][0])):
        if not pieces[i]:
            continue
        start = len(rows)
        longest = 0
        for _, part in groupby(pieces[i], itemgetter(0)):
            left = len(rows)
            rows.extend(row for _, row in part)
            if len(rows) - left > longest:
                longest = len(rows) - left
                sections[i] = (left, len(rows))
        pages[i] = (start, len(rows))
        directory = directories[i]
        first = folders[directory][0] if directory in folders else start
        folders[directory] = (first, len(rows))

    # Identical spans need just one report, including on single-page topics.
    spans = {(0, len(rows)): None}
    for i in priority:
        if i not in pages:
            continue
        for span in (folders[directories[i]], pages[i], sections[i]):
            spans[span] = None
            if len(spans) == 256:
                break
        if len(spans) == 256:
            break
    bounds = (0, 161, 401, 801, 2147483647)
    requests = tuple(
        (left, right, lo, hi)
        for left, right in spans
        for lo, hi in zip(bounds, bounds[1:])
    )
    return tuple(rows), requests
