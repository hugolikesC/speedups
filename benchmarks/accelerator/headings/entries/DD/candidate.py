# Scan directly for hashes on pages without fences.
import re


# A literal first character lets the engine skip prose between hashes.
# Each lookbehind checks just one permitted indentation, including line one.
_PLAIN = re.compile(
    r"(?m)(#(?:(?<=^#)|(?<=^ #)|(?<=^  #)|(?<=^   #))#{0,5})(?:[ \t]+|$)(.*)"
)
_MIXED = re.compile(
    r"\n {0,3}(#{1,6}(?=[ \t\n]|\Z)|`{3,}|~{3,})[ \t]*(.*)"
)


def headings(text):
    if "#" not in text:
        return ()

    mixed = ("`" in text and "```" in text) or ("~" in text and "~~~" in text)
    if mixed:
        # Only a possible first-line marker needs a synthetic newline.
        matches = _MIXED.findall("\n" + text if text[0] in "# `~" else text)
    else:
        matches = _PLAIN.findall(text)

    rows = []
    fence = ""
    for mark, title in matches:
        if mixed:
            if fence:
                # The pattern already consumed all leading spaces and tabs.
                if not title and mark.startswith(fence):
                    fence = ""
                continue
            if mark[0] != "#":
                fence = mark
                continue

        if title and title[-1] in " \t#":
            title = title.rstrip(" \t")
            if title and title[-1] == "#":
                bare = title.rstrip("#")
                if not bare or bare[-1] in " \t":
                    title = bare.rstrip(" \t")
        rows.append((len(mark), title))
    return tuple(rows)
