from collections import defaultdict


TITLE = "Group bins by product and share stock report decoding"
IDEA = (
    "Visit product groups in code order until the requested prefix is full, "
    "decoding each distinct report only in groups with ties. "
    "Simple integer fields can be read directly, but varied JSON layouts "
    "can require the full parser and unique reports gain nothing from caching."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return tuple(rows)
    remaining = len(rows) if limit is None else limit
    groups = defaultdict(list)
    for row in rows:
        groups[row[0]].append(row)

    changes = {}

    def adjustment(row):
        text = row[2]
        change = changes.get(text)
        if change is None:
            fields = text.split('"', 5)
            if len(fields) == 5 and fields[1] == "expected" and fields[3] == "counted":
                # The only quoted strings are the two field names.
                try:
                    expected = int(fields[2].strip(":, \r\n\t"))
                    counted = int(fields[4].strip(":} \r\n\t"))
                    change = counted - expected
                except ValueError:
                    pass
            if change is None:
                change = secondary(row)
            changes[text] = change
        return change

    result = []
    products = (min(groups),) if remaining == 1 else sorted(groups)
    for product in products:
        bins = groups[product]
        size = len(bins)
        if size > 1:
            if remaining == 1:
                result.append(min(bins, key=adjustment))
                break
            bins.sort(key=adjustment)
        if size > remaining:
            result.extend(bins[:remaining])
            break
        result.extend(bins)
        remaining -= size
        if remaining == 0:
            break
    return tuple(result)
