"""Search documentation for recurring issues and cautions near section changes."""

from collections import Counter
from itertools import accumulate
import re


_TERMS = (b"error", b"fail", b"issue", b"warning", b"cannot", b"do not", b"must not", b"only if")
_HEADING = re.compile(rb"^ {0,3}#{1,6}[ \t]+", re.MULTILINE)


def _priorities(docs):
    incoming = Counter(
        target
        for source, (_, _, links) in enumerate(docs)
        for target in dict.fromkeys(links)
        if target != source
    )
    # Take one file per directory before taking a second from any directory.
    ranks = Counter()
    for score, path, i in sorted(
        (-incoming[i], path, i) for i, (path, text, _) in enumerate(docs) if text
    ):
        directory = path.rpartition("/")[0]
        yield ranks[directory], score, path, i
        ranks[directory] += 1


def _windows(page, allowance):
    full = (0, len(page))
    yield full
    # Limit context to the two sections that touch the heading.
    starts = (0,) + tuple(m.start() for m in _HEADING.finditer(page) if m.start()) + (len(page),)
    spans = tuple(
        (max(prev, boundary - 256), min(after, boundary + 256))
        for prev, boundary, after in zip(starts, starts[1:], starts[2:])
    )
    if spans == (full,):
        return
    take = min(len(spans), allowance - 1)
    for i in range(take):
        yield spans[i * (len(spans) - 1) // max(1, take - 1)]


def build(docs):
    """Return the sampled ASCII-folded Markdown and byte-range requests."""
    chosen = tuple(i for _, _, _, i in sorted(_priorities(docs))[:32])
    if not chosen:
        return b"", ()
    # Reserve one byte per file for separators and share both budgets equally.
    limit = 131072 // len(chosen) - 1
    allowance = 1024 // (len(_TERMS) * len(chosen))
    pages = tuple(docs[i][1][:limit].lower() for i in chosen)
    offsets = accumulate((len(page) + 1 for page in pages), initial=0)
    requests = tuple(
        (offset + left, offset + right, term)
        for page, offset in zip(pages, offsets)
        for left, right in _windows(page, allowance)
        for term in _TERMS
    )
    return b"\n".join(pages), requests
