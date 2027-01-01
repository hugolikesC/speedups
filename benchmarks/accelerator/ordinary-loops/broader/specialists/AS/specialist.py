"""Count distinct transcript words that occur at least three times.

Fold both ASCII letter ranges to lowercase and turn delimiters into spaces
in one byte translation. Splitting and counting then use byte strings as keys.
"""

from collections import Counter


def total(transcript):
    # Even three one-letter words require two separators.
    if len(transcript) < 5:
        return 0

    letters = b"abcdefghijklmnopqrstuvwxyz"
    # The gaps cover bytes before A, between Z and a, and after z.
    table = b" " * 65 + letters + b" " * 6 + letters + b" " * 133
    if transcript.isascii():
        words = transcript.encode("ascii").translate(table).split()
    else:
        # Preserve the original Unicode lowercasing and ASCII-only mapping.
        words = transcript.lower().translate(table[:128]).split()
    if len(words) < 3:
        return 0
    counts = Counter(words)
    return sum(1 for frequency in counts.values() if frequency >= 3)
