from heapq import nsmallest


TITLE = "File-first selection with deferred diagnostic parsing"
IDEA = (
    "For one result, retain the smallest file seen and parse line numbers only "
    "if distinct reports tie in the winning file. Longer prefixes group by file "
    "before parsing, which can take linear space even for a short result."
)


def _first(rows, secondary):
    stream = iter(rows)
    winner = next(stream)
    smallest = winner[0]
    reports = None
    for row in stream:
        name = row[0]
        if name <= smallest:
            if name < smallest:
                winner, smallest, reports = row, name, None
            elif row[1] != winner[1]:
                if reports is None:
                    reports = {winner[1]: winner}
                reports.setdefault(row[1], row)
    # Equal reports have the same line. Keep their earliest representatives.
    return winner if reports is None else min(reports.values(), key=secondary)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1 or len(rows) == 1:
        return (_first(rows, secondary),)

    take = len(rows) if limit is None else min(len(rows), limit)
    first, groups = {}, {}
    for row in rows:
        name = row[0]
        prior = first.get(name)
        if prior is None:
            first[name] = row
        else:
            groups.setdefault(name, [prior]).append(row)

    lines = {}

    def line(row):
        report = row[1]
        value = lines.get(report)
        if value is None:
            lines[report] = value = secondary(row)
        return value

    result = []
    for name in nsmallest(take, first):
        group = groups.get(name)
        if group is None:
            result.append(first[name])
        else:
            result.extend(nsmallest(take - len(result), group, key=line))
        if len(result) == take:
            break
    return tuple(result)
