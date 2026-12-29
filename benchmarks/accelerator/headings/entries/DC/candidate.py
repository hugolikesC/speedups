"""Extract headings in document order, skipping whole fenced blocks."""
import re


_BLOCKS = re.compile(
    # Reject ordinary lines before trying the branches and indentation.
    r"\n(?=[ #`~]) {0,3}(?:"
    # End on a non-hash and any attached hashes, or on a hash just
    # before a separate closing run. An absent capture gives an empty title.
    r"(#{1,6})(?:[ \t]+([^\n]*(?:[^ \t\n#]#*|#(?=[ \t]+#)))?|$)"
    # The first matching closer wins. End of input always succeeds,
    # so an unclosed fence cannot force a search for a shorter opener.
    r"|(`{3,}|~{3,})[^\n]*(?:\n[^\n]*)*?"
    r"(?:\n {0,3}\3(?:(?<=`)`*|(?<=~)~*)[ \t]*$|\Z))",
    re.MULTILINE,
)


def headings(text):
    if "#" not in text:
        return ()
    if text[0] in " #`~":
        text = "\n" + text
    return tuple([
        (len(mark), title)
        for mark, title, _ in _BLOCKS.findall(text)
        if mark
    ])
