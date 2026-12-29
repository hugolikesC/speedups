import re

# Keep the newline literal first. A fence needs only one character of its suffix.
_MARKERS = re.compile(
    r"\n {0,3}(?:(#{1,6})(?![^ \t\n])[ \t]*(.*[^ \t\n]|)"
    r"|(`{3,}|~{3,})[ \t]*(.?))"
)


def headings(text):
    if "#" not in text:
        return ()
    if text[0] in "#`~ ":
        text = "\n" + text

    rows = []
    fence = ""
    for hashes, title, marker, extra in _MARKERS.findall(text):
        if marker:
            if not fence:
                fence = marker
            elif not extra and marker.startswith(fence):
                fence = ""
        elif not fence:
            if title and title[-1] == "#":
                bare = title.rstrip("#")
                if not bare or bare[-1] in " \t":
                    title = bare.rstrip(" \t")
            rows.append((len(hashes), title))
    return tuple(rows)
