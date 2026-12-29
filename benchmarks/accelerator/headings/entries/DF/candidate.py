import re


_MARKER = re.compile(
    r"\n(?=[ #`~]) {0,3}(#{1,6}(?![^ \t\n])|`{3,}|~{3,})[ \t]*(.*)"
)


def headings(text):
    rows = []
    fence = ""
    for mark, title in _MARKER.findall("\n" + text):
        if fence:
            if not title and mark.startswith(fence):
                fence = ""
        elif mark[0] != "#":
            fence = mark
        else:
            if title and title[-1] in " \t#":
                title = title.rstrip(" \t")
                if title.endswith("#"):
                    bare = title.rstrip("#")
                    if not bare or bare[-1] in " \t":
                        title = bare.rstrip(" \t")
            rows.append((len(mark), title))
    return tuple(rows)
