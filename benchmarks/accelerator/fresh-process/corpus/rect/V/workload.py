"""Editorial review of opening heading lengths and document word counts."""

import re
from itertools import accumulate


_MAX = 2**31 - 1
_BANDS = ((-1, 0), (0, 1), (1, 16), (16, 31), (31, 46), (46, 61), (61, 81), (81, _MAX))
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
_HEADING = re.compile(r" {0,3}#{1,6}(?=[ \t]|$)(.*)")
_WORD = re.compile(r"[^\W_]+")


def _file_row(content):
    width = -1
    words = 0
    fence = None
    for line in content.decode("utf-8-sig").splitlines():
        marker = _FENCE.match(line)
        if fence is not None:
            if marker and marker[1].startswith(fence) and not line[marker.end():].strip(" \t"):
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue

        words += len(_WORD.findall(line))
        if width == -1:
            match = _HEADING.match(line)
            if match:
                title = match[1].strip(" \t")
                base = title.rstrip("#")
                if base != title and (not base or base[-1] in " \t"):
                    title = base.rstrip(" \t")
                # Reserve the largest signed key as an exclusive upper bound.
                width = min(len(title), _MAX - 1)
    return width, min(words, _MAX)


def _spans(docs):
    n = len(docs)
    incoming = [0] * n
    directories = {}
    for i, (path, _, links) in enumerate(docs):
        for target in links:
            incoming[target] += 1
        folder = path.rpartition("/")[0]
        while folder:
            # In path order every directory subtree occupies a single span.
            first = directories.get(folder, (i, i))[0]
            directories[folder] = first, i + 1
            folder = folder.rpartition("/")[0]

    prefix = tuple(accumulate(incoming, initial=0))

    def priority(span):
        left, right = span
        return prefix[left] - prefix[right], left, right

    spans = {(0, n): None}
    pages = tuple((i, min(i + 50, n)) for i in range(0, n, 50))
    for page in sorted(pages, key=priority):
        spans[page] = None
    for span in sorted(directories.values(), key=priority):
        if len(spans) == 1024 // len(_BANDS):
            break
        if span[1] - span[0] >= 2:
            spans[span] = None
    return tuple(spans)


def build(docs):
    rows = tuple(_file_row(content) for _, content, _ in docs)
    requests = tuple(
        (left, right, lo, hi)
        for left, right in _spans(docs)
        for lo, hi in _BANDS
    )
    return rows, requests
