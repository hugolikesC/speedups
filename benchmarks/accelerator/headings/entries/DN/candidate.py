import re

# Starting with a literal hash lets the search skip directly to it.
# Check each possible indentation at a fixed distance behind that hash.
_PLAIN = re.compile(
    r"(?m)(#(?:(?<=^#)|(?<=^ #)|(?<=^  #)|(?<=^   #))#{0,5})(?:[ \t]+|$)(.*)"
)
_MIXED = re.compile(
    r"\n(?=[ #`~]) {0,3}(#{1,6}(?=[ \t\n]|\Z)|`{3,}|~{3,})[ \t]*(.*)"
)


def headings(text):
    last = text.rfind("#")
    if last < 0:
        return ()

    # Keep the complete last possible title. Later fences cannot affect it.
    stop = text.find("\n", last)
    if stop < 0:
        stop = len(text)

    # Even the shortest fence line needs three marks and a newline.
    if last < 4 or (
        ("`" not in text or text.find("```", 0, last) < 0)
        and ("~" not in text or text.find("~~~", 0, last) < 0)
    ):
        hits = _PLAIN.findall(text, 0, stop)
    else:
        if text[0] in " #`~":
            text = "\n" + (text[:stop] if 2 * stop < len(text) else text)
            stop += 1
        hits = _MIXED.findall(text, 0, stop)

    rows = []
    fence = ""
    for mark, title in hits:
        if fence:
            if not title and mark.startswith(fence):
                fence = ""
        elif mark[0] != "#":
            fence = mark
        else:
            title = title.rstrip(" \t")
            if title and title[-1] == "#":
                base = title.rstrip("#")
                if not base or base[-1] in " \t":
                    title = base.rstrip(" \t")
            rows.append((len(mark), title))
    return tuple(rows)
