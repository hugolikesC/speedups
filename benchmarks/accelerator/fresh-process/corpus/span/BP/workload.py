"""Fenced example line counts for a documentation review queue."""


def _code_lines(content):
    fence = b""
    count = 0
    for line in content.splitlines():
        text = line.lstrip(b" ")
        shallow = len(line) - len(text) <= 3
        if fence:
            if (shallow and text.startswith(fence)
                    and not text.lstrip(fence[:1]).strip(b" \t")):
                fence = b""
            else:
                count += 1
        elif shallow and text.startswith((b"```", b"~~~")):
            marker = text[:1]
            info = text.lstrip(marker)
            if marker == b"`" and marker in info:
                continue
            fence = text[:len(text) - len(info)]
    return min(count, 2**31 - 1)


def _linked_runs(targets):
    """Yield maximal runs of two or more consecutive linked document IDs."""
    ids = sorted(set(targets))
    if not ids:
        return
    start = last = ids[0]
    for i in ids[1:]:
        if i != last + 1:
            if start < last:
                yield start, last + 1
            start = i
        last = i
    if start < last:
        yield start, last + 1


def build(docs):
    n = len(docs)
    values = tuple(_code_lines(content) for _, content, _ in docs)

    # Keep one corpus overview and a complete partition into reviewer packets.
    requests = [(0, n)]
    if n > 10:
        requests.extend((i, min(i + 10, n)) for i in range(0, n, 10))

    folders = {}
    extra = set()
    for i, (path, _, targets) in enumerate(docs):
        # Paths sharing a directory prefix are consecutive in path order.
        slash = path.find("/")
        while slash >= 0:
            prefix = path[:slash + 1]
            start = folders[prefix][0] if prefix in folders else i
            folders[prefix] = (start, i + 1)
            slash = path.find("/", slash + 1)
        extra.update(_linked_runs(targets))

    extra.update(span for span in folders.values() if span[1] - span[0] >= 2)
    extra.difference_update(requests)
    ordered = sorted(extra, key=lambda span: (span[0] - span[1], span[0]))
    requests.extend(ordered[:1024 - len(requests)])
    return values, tuple(requests)
