"""Paragraph lengths for reviewing linked pages and their nested sections."""

from io import StringIO
import re


_PARAGRAPHS = 65_535
_WINDOWS = 1_024
_HEADING = re.compile(r"^(#{1,6})(?=\s|$)")
_FENCE = re.compile(r"^(`{3,}|~{3,})")


def _blocks(content):
    """Emit (heading depth, 0) or (0, paragraph length) in reading order."""
    words = 0
    fence = ""
    for raw in StringIO(content.decode("utf-8-sig"), newline=None):
        line = raw.strip()
        if fence:
            if line.startswith(fence) and not line.lstrip(fence[0]):
                fence = ""
            continue
        heading = _HEADING.match(line)
        marker = _FENCE.match(line)
        if line and not heading and not marker:
            words += len(line.split())
            continue
        if words:
            yield 0, min(words, 2**31 - 1)
            words = 0
        if heading:
            yield len(heading[1]), 0
        elif marker:
            fence = marker[1]
    if words:
        yield 0, min(words, 2**31 - 1)


def _page(content, values):
    start = len(values)
    open_sections = []
    spans = set()
    for level, count in _blocks(content):
        if count:
            values.append(count)
            if len(values) == _PARAGRAPHS:
                break
        else:
            while open_sections and open_sections[-1][0] >= level:
                _, left = open_sections.pop()
                if left < len(values):
                    spans.add((left, len(values)))
            open_sections.append((level, len(values)))

    stop = len(values)
    spans.add((start, stop))
    spans.update((left, stop) for _, left in open_sections if left < stop)
    return sorted(spans, key=lambda span: (span[0], -span[1]))


def build(docs):
    """Return word counts and half-open paragraph intervals for editorial review."""
    incoming = [0] * len(docs)
    for source, (_, _, links) in enumerate(docs):
        for target in dict.fromkeys(links):
            if target != source:
                incoming[target] += 1
    order = sorted(range(len(docs)), key=lambda i: (-incoming[i], docs[i][0]))
    values = []
    requests = []
    seen = set()
    for i in order:
        for span in _page(docs[i][1], values):
            if span not in seen:
                seen.add(span)
                requests.append(span)
                if len(requests) == _WINDOWS:
                    break
        if len(values) == _PARAGRAPHS or len(requests) == _WINDOWS:
            break
    return tuple(values), tuple(requests)
