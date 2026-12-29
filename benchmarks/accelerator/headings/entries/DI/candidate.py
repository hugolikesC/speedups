import re


# Reject unrelated line starts before trying the three markers. Consuming
# spaces and tabs here leaves an empty suffix on every possible fence closer.
_LINES = re.compile(
    r"\n(?=[ #`~]) {0,3}(#{1,6}(?![^ \t\n])|`{3,}|~{3,})[ \t]*(.*)"
)


def _finish(title):
    title = title.rstrip(" \t")
    if title.endswith("#"):
        bare = title.rstrip("#")
        if not bare or bare[-1] in " \t":
            return bare.rstrip(" \t")
    return title


def headings(text):
    if "#" not in text:
        return ()
    hits = _LINES.findall("\n" + text)
    if not hits:
        return ()
    # A final artificial fence can change only the discarded end state.
    if len(hits) & 1:
        hits.append(("~~~", ""))
    stream = iter(hits)
    rows = []
    fence = ""
    for (a, left), (b, right) in zip(stream, stream):
        if fence:
            if left or not a.startswith(fence):
                if not right and b.startswith(fence):
                    fence = ""
                continue
            fence = ""
        elif a[0] != "#":
            # The first marker opens a block. Only the second can close it.
            if right or (a != b and not b.startswith(a)):
                fence = a
            continue
        else:
            if left and left[-1] in " \t#":
                left = _finish(left)
            rows.append((len(a), left))

        # The second marker is outside a block in both remaining cases.
        if b[0] == "#":
            if right and right[-1] in " \t#":
                right = _finish(right)
            rows.append((len(b), right))
        else:
            fence = b
    return tuple(rows)
