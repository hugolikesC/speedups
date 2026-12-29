import re

# Keep the leading LF literal. Each alternative also begins with a literal.
_LINE = re.compile(r"\n {0,3}(##{0,5}(?![^ \t\n])|``{2,}|~~{2,})(.*)")


def headings(text):
    last = text.rfind("#")
    if last < 0:
        return ()
    # Preserve the whole final possible title, including any carriage return.
    end = text.find("\n", last)
    if end < 0:
        end = len(text)

    # Only the first line can need an artificial LF.
    if text[0] in "# `~":
        first = text.find("\n", 0, end)
        if first < 0:
            first = end
        marks = _LINE.findall("\n" + text[:first])
        if first < end:
            marks.extend(_LINE.findall(text, first, end))
    else:
        marks = _LINE.findall(text, 0, end)

    rows = []
    stream = iter(marks)
    for marker, rest in stream:
        if marker[0] != "#":
            for other, tail in stream:
                if other.startswith(marker) and not tail.strip(" \t"):
                    break
            continue
        title = rest.strip(" \t")
        if title.endswith("#"):
            bare = title.rstrip("#")
            if not bare or bare[-1] in " \t":
                title = bare.rstrip(" \t")
        rows.append((len(marker), title))
    return tuple(rows)
