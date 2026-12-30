from operator import itemgetter

TITLE = "Category runs with lazy title comparison"
IDEA = (
    "Reverse the input so descending exports form an ascending run, then sort by "
    "category and compare paired titles by their first nonspace character after "
    "case folding. Large tied groups cost extra work to restore input order and "
    "can still require a full title sort."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    stop = n if limit is None else min(n, limit)
    ordered = list(rows)
    ordered.reverse()
    ordered.sort(key=itemgetter(0))

    i = 0
    while i < stop:
        first = ordered[i]
        code = first[0]
        j = i + 1
        if j == n or ordered[j][0] != code:
            i = j
            continue

        second = ordered[j]
        j += 1
        if j == n or ordered[j][0] != code:
            a = first[1].casefold().lstrip()
            b = second[1].casefold().lstrip()
            # Collapsing internal whitespace cannot change a leading difference.
            if a[:1] == b[:1] and a != b:
                a = " ".join(a.split())
                b = " ".join(b.split())
            # The second row came earlier in the input, so it wins ties.
            if b <= a:
                ordered[i], ordered[i + 1] = second, first
        else:
            while j < n and ordered[j][0] == code:
                j += 1
            group = ordered[i:j]
            group.reverse()
            if stop == i + 1:
                ordered[i] = min(group, key=secondary)
            else:
                group.sort(key=secondary)
                ordered[i:j] = group
        i = j
    return tuple(ordered if stop == n else ordered[:stop])
