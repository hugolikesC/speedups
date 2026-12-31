"""Requests for an editor auditing recurring commands in Markdown examples."""

import re


_FENCE = re.compile(rb"(?m)^ {0,3}(`{3,}|~{3,})([^\n]*)\n?")
_COMMAND = re.compile(
    rb"(?m)^[ \t]*(?:(?:\$|%|>>>|>|PS>)[ \t]+)?(?:\./)?"
    rb"([A-Za-z_][A-Za-z0-9_.+-]{0,63})(?=[ \t\r\n(;])"
)


def _page(content):
    """Keep a prefix of complete example lines from closed fences."""
    marker = None
    excerpt = bytearray()
    for match in _FENCE.finditer(content):
        fence, info = match.groups()
        if marker is None:
            if fence.startswith(b"`") and b"`" in info:
                continue
            marker = fence
            start = match.end()
        elif fence.startswith(marker) and not info.strip(b" \t\r"):
            stop = min(match.start(), start + 512 - len(excerpt))
            excerpt.extend(content[start:stop])
            if stop < match.start() or len(excerpt) == 512:
                del excerpt[excerpt.rfind(b"\n") + 1:]
                break
            marker = None

    command = _COMMAND.search(excerpt)
    if command:
        return bytes(excerpt), command.group(1)
    return None


def _spread(ids, count):
    if len(ids) <= count:
        return ids
    if count == 1:
        return (ids[len(ids) // 2],)
    return tuple(ids[i * (len(ids) - 1) // (count - 1)] for i in range(count))


def _select(pages, docs):
    ids = tuple(pages)
    if len(ids) <= 256:
        return ids
    # Retain both ends of links where possible while sampling across paths.
    anchors = _spread(ids, 128)
    chosen = set(anchors)
    for i in anchors:
        for target in docs[i][2]:
            if target in pages and target not in chosen:
                chosen.add(target)
                break
    remaining = tuple(i for i in ids if i not in chosen)
    chosen.update(_spread(remaining, 256 - len(chosen)))
    return tuple(i for i in ids if i in chosen)


def build(docs):
    pages = {}
    for i, (_, content, _) in enumerate(docs):
        page = _page(content)
        if page is not None:
            pages[i] = page

    selected = _select(pages, docs)
    data = bytearray()
    spans = {}
    for i in selected:
        start = len(data)
        data.extend(pages[i][0])
        spans[i] = start, len(data)

    requests = {}
    folders = {}
    for i in selected:
        path, _, links = docs[i]
        word = pages[i][1]
        requests[(*spans[i], word)] = None
        for target in links:
            if target != i and target in spans:
                requests[(*spans[target], word)] = None
                break

        # Sorted relative paths make each directory subtree contiguous.
        directory = path[:path.rfind("/") + 1]
        if directory not in folders:
            members = tuple(j for j in selected if docs[j][0].startswith(directory))
            folders[directory] = spans[members[0]][0], spans[members[-1]][1]
        requests[(*folders[directory], word)] = None
        requests[(0, len(data), word)] = None
    return bytes(data), tuple(requests)
