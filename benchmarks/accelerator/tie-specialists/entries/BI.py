from collections import defaultdict

TITLE = "Stable suffix groups with deferred block counts"
IDEA = ("Group archive entries by their stored suffix, then parse byte counts only "
        "for groups that reach the requested prefix and contain competing entries. "
        "Even a short prefix requires storing a reference to every row.")


def _blocks(row):
    return (int(row[2]) + 4095) >> 12


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    if len(rows) < 2:
        return tuple(rows)

    groups = defaultdict(list)
    for row in rows:
        groups[row[1]].append(row)

    remaining = len(rows) if limit is None else limit
    suffixes = (min(groups),) if remaining == 1 else sorted(groups)
    result = []
    for suffix in suffixes:
        group = groups[suffix]
        size = len(group)
        if size > 1:
            if remaining == 1:
                result.append(min(group, key=_blocks))
                break
            group.sort(key=_blocks)
        if size > remaining:
            result.extend(group[:remaining])
            break
        result.extend(group)
        remaining -= size
        if remaining == 0:
            break
    return tuple(result)
