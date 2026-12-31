"""Generate a single SQLite statement for weighted joins on a table tree."""


def _aggregate(index, key, children):
    sources = [f"FROM t{index} AS r"]
    counts = []
    weights = ["r.w"]
    for child, parent_key in children:
        sources.append(f"JOIN {child} ON {child}.join_key = {parent_key}")
        counts.append(f"{child}.ways")
        weights.append(f"{child}.weight_sum")

    count = f"SUM({' * '.join(counts)})" if counts else "COUNT(*)"
    total = f"SUM({' * '.join(weights)})"
    if index:
        fields = f"{key} AS join_key, {count} AS ways, {total} AS weight_sum"
    else:
        fields = f'{key} AS label, {count} AS "count", {total} AS weighted_total'
    return "\n".join((f"SELECT {fields}", *sources, f"GROUP BY {key}"))


def query(edges, group):
    """Materialize every nonroot table once, grouped by its incoming key."""
    columns = ("r.w", "r.k1", "r.k2", "r.k3")
    keys = [columns[group]]
    children = [[] for _ in range(len(edges) + 1)]
    for child, (parent, a, b) in enumerate(edges, 1):
        children[parent].append((f"s{child}", columns[a]))
        keys.append(columns[b])

    # Parents have smaller indices, so descendants are defined first.
    parts = []
    for i in range(len(edges), 0, -1):
        body = _aggregate(i, keys[i], children[i])
        parts.append(f"s{i} AS MATERIALIZED (\n{body}\n)")
    prefix = "WITH " + ",\n".join(parts) + "\n" if parts else ""
    root = _aggregate(0, keys[0], children[0])
    return f"{prefix}{root}\nORDER BY {keys[0]} ASC"
