"""Generate one SQLite query for grouped statistics over a tree join."""


def query(edges, group):
    """Use one keyed aggregate per subtree and order only the root result."""
    columns = (None, "k1", "k2", "k3")
    keys = [columns[group]]
    children = [[] for _ in range(len(edges) + 1)]
    for child, (parent, a, b) in enumerate(edges, 1):
        keys.append(columns[b])
        children[parent].append((columns[a], f"g{child}"))

    def aggregate(i):
        table = f"t{i}"
        key = f"{table}.{keys[i]}"
        joins = []
        counts = []
        weights = [f"{table}.w"]
        for column, child in children[i]:
            joins.append(f"JOIN {child} ON {child}.k = {table}.{column}")
            counts.append(f"{child}.n")
            weights.append(f"{child}.s")

        count = f"SUM({' * '.join(counts)})" if counts else "COUNT(*)"
        total = f"SUM({' * '.join(weights)})"
        if i == 0:
            key += " AS label"
            count += ' AS "count"'
            total += " AS weighted_total"
        select = f"SELECT {key}, {count}, {total}"
        return "\n".join((select, f"FROM {table}", *joins, "GROUP BY 1"))

    root = aggregate(0) + "\nORDER BY 1"
    if not edges:
        return root
    # Every child has a larger index. Define each summary before its only use.
    definitions = (
        f"g{i}(k, n, s) AS (\n{aggregate(i)}\n)"
        for i in range(len(edges), 0, -1)
    )
    return "WITH " + ",\n".join(definitions) + "\n" + root
