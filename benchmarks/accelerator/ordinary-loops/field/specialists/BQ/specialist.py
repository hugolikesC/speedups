"""Count shared titles by removing them from a private set.

Start with the distinct codes in one sales log. Each code in the other
log can remove at most one entry, even when either shop sold many copies.
The decrease in set size gives the answer without building a second set.
"""


def total(first, second):
    if not first or not second:
        return 0
    if len(first) > len(second):
        first, second = second, first
    if len(first) == 1:
        return int(first[0] in second)

    unmatched = set(first)
    distinct = len(unmatched)
    unmatched.difference_update(second)
    return distinct - len(unmatched)
