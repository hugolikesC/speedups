"""Collect Markdown table column counts for a documentation layout review."""

import re


def _widths(content):
    header = b""
    fence = b""
    in_table = False
    for raw in content.splitlines():
        line = raw.strip(b" \t")
        if fence:
            if line.startswith(fence) and not line.strip(fence[:1]):
                fence = b""
            continue
        if raw.startswith((b"    ", b"\t")):
            header = b""
            in_table = False
            continue
        if line.startswith((b"```", b"~~~")):
            fence = line[:len(line) - len(line.lstrip(line[:1]))]
            header = b""
            in_table = False
            continue
        if b"|" not in line:
            header = b""
            in_table = False
            continue
        if in_table:
            continue

        # Only a delimiter row can confirm that the previous line is a header.
        if header and b"-" in line and not line.strip(b" \t:|-"):
            cells = line.removeprefix(b"|").removesuffix(b"|").split(b"|")
            if all(re.fullmatch(rb"[ \t]*:?-+:?[ \t]*", cell) for cell in cells):
                # Consume escapes in pairs before testing for outer pipes.
                clean = re.sub(rb"\\.", b"x", header)
                inside = clean.removeprefix(b"|").removesuffix(b"|")
                if b"|" in clean and inside.count(b"|") + 1 == len(cells):
                    yield len(cells)
                    in_table = True
        header = line


def _priority_order(docs):
    readers = [0] * len(docs)
    for source, (_, _, links) in enumerate(docs):
        for target in dict.fromkeys(links):
            if target != source:
                readers[target] += 1

    def priority(i):
        path = docs[i][0]
        return ("bench" not in path.casefold(), -readers[i], path)

    return sorted(range(len(docs)), key=priority)


def build(docs):
    values = []
    guides = []
    for i in _priority_order(docs):
        start = len(values)
        for width in _widths(docs[i][1]):
            values.append(width)
            if len(values) == 65535:
                break
        if len(values) > start:
            guides.append((start, len(values)))
        if len(values) == 65535:
            break

    # Always include the complete retained queue, even if it is empty.
    n = len(values)
    requests = dict.fromkeys(((0, n), *guides[:512]))
    windows = max(0, n - 7)
    take = min(windows, 1024 - len(requests))
    for i in range(take):
        left = i * (windows - 1) // max(1, take - 1)
        requests[left, left + 8] = None
    return tuple(values), tuple(requests)
