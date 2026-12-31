"""Compile a tree of integer equijoins into one SQLite statement."""


def _select(source, key, links, *, aggregate):
    """Join child summaries to raw rows or to one subtotal per label."""
    label = f"p.{key}"
    joins = "".join(
        f"\nJOIN s{i} ON s{i}.label = p.{column}" for i, column in links
    )
    counts = [f's{i}."count"' for i, _ in links]
    weights = [f"s{i}.weighted_total" for i, _ in links]
    if aggregate:
        count = "SUM(" + " * ".join(counts) + ")" if counts else "COUNT(*)"
        total = "SUM(" + " * ".join(["p.w", *weights]) + ")"
        grouping = f"\nGROUP BY {label}"
    else:
        count = " * ".join(['p."count"', *counts])
        total = " * ".join(["p.weighted_total", *weights])
        grouping = ""
    return (
        f'SELECT {label} AS label, {count} AS "count", {total} AS weighted_total'
        f"\nFROM {source} AS p{joins}{grouping}"
    )


def query(edges, group):
    """Return the grouped SELECT for t0 through tN, in signed label order."""
    keys = ("", "k1", "k2", "k3")
    labels = [keys[group]]
    children = [[] for _ in range(len(edges) + 1)]
    for child, (parent, a, b) in enumerate(edges, 1):
        labels.append(keys[b])
        children[parent].append((child, keys[a]))

    # Parent indices precede their children, so reverse order is bottom up.
    ctes = []
    for i in reversed(range(len(labels))):
        before = []
        after = []
        for child, column in children[i]:
            if column == labels[i]:
                # This factor is constant throughout a group.
                after.append((child, "label"))
            else:
                before.append((child, column))
        sql = _select(f"t{i}", labels[i], before, aggregate=True)
        if after:
            ctes.append(f"b{i} AS (\n{sql}\n)")
            sql = _select(f"b{i}", "label", after, aggregate=False)
        if i:
            ctes.append(f"s{i} AS (\n{sql}\n)")

    prefix = "WITH " + ",\n".join(ctes) + "\n" if ctes else ""
    return prefix + sql + "\nORDER BY 1 ASC"
