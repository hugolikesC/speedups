import re


# Each branch starts with a literal. Its group holds the remaining marks.
_MARKER = re.compile(
    r"\n {0,3}(?:#(#{0,5})(?=[ \t\n]|\Z)[ \t]*(.*)|`(`{2,}).*|~(~{2,}).*)"
)
_INDENT = ("\n", "\n ", "\n  ", "\n   ")
_TAIL = re.compile(r"(?:`+|~+)[ \t]*")


def _resume(text, fence, pos):
    width = len(fence)
    while (at := text.find(fence, pos)) >= 0:
        # Only the first occurrence on a line can start a closing fence.
        after = at + width
        pos = text.find("\n", after)
        if pos < 0:
            break
        if text.endswith(_INDENT, 0, at):
            # Include the last known mark to require the same character.
            if after == pos or _TAIL.fullmatch(text, after - 1, pos):
                return pos

    # Even a valid closer on the last line leaves no more headings.
    return len(text)


def headings(text):
    if "#" not in text:
        return ()
    rows = []
    search = _MARKER.search
    pos = 0
    match = None
    if text[0] in " #`~":
        # Supply the missing newline without copying the whole document.
        pos = text.find("\n")
        if pos < 0:
            pos = len(text)
        match = _MARKER.match("\n" + text[:pos])

    while True:
        if match is None:
            match = search(text, pos)
            if match is None:
                return tuple(rows)
            pos = match.end()

        hashes = match[1]
        if hashes is None:
            run = match[3] or match[4]
            pos = _resume(text, run[0] + run, pos)
        else:
            title = match[2].rstrip(" \t")
            if title.endswith("#"):
                bare = title.rstrip("#")
                if not bare or bare[-1] in " \t":
                    title = bare.rstrip(" \t")
            rows.append((1 + len(hashes), title))
        match = None
