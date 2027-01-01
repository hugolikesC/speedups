"""Count stockroom notes containing a whole, case-sensitive supply name.

Search the original text without splitting every note. A newline is already
a valid boundary on either side of a name. After a match, skip directly to
the next line so several mentions in one note contribute just one.
"""

_WORD = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"


def total(text, phrase):
    size = len(text)
    width = len(phrase)
    if not width or width > size or "\n" in phrase:
        return 0

    find = text.find
    # An overlap inside an ASCII alphanumeric name always has a word
    # character on its left. Other phrases may have valid overlaps.
    retry = width if phrase.isascii() and phrase.isalnum() else 1
    count = 0
    pos = 0
    while (start := find(phrase, pos)) >= 0:
        end = start + width
        if (start and text[start - 1] in _WORD) or (end < size and text[end] in _WORD):
            pos = start + retry
            continue
        count += 1
        newline = find("\n", end)
        if newline < 0:
            break
        pos = newline + 1
    return count
