import re

MARKER = re.compile(r"\n {0,3}(#{1,6}(?=[ \t\n]|\Z)|`{3,}|~{3,})([^\n]*)")


def headings(text):
    rows = []
    fence = ""
    for mark, rest in MARKER.findall("\n"+text):
        if fence:
            if mark.startswith(fence) and not rest.strip(" \t"):
                fence = ""
        elif mark[0] != "#":
            fence = mark
        else:
            title = rest.strip(" \t")
            if title.endswith("#"):
                bare = title.rstrip("#")
                if not bare or bare[-1] in " \t":
                    title = bare.rstrip(" \t")
            rows.append((len(mark), title))
    return tuple(rows)
