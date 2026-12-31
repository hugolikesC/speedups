"""Direct SQLite join and grouped aggregates for integer-weighted trees."""


def query(edges, group):
    """Build one SELECT for the fixed schema using only internal identifiers."""
    tables = tuple(f"t{i}" for i in range(len(edges) + 1))
    columns = ("w", "k1", "k2", "k3")
    label = f"t0.{columns[group]}"
    weights = " * ".join(f"{table}.w" for table in tables)
    lines = [
        f"SELECT {label} AS label, COUNT(*) AS count, SUM({weights}) AS weighted_total",
        "FROM t0",
    ]
    for child, (parent, a, b) in enumerate(edges, 1):
        lines.append(
            f"JOIN {tables[child]} ON "
            f"{tables[parent]}.{columns[a]} = {tables[child]}.{columns[b]}"
        )
    lines.append(f"GROUP BY {label} ORDER BY {label} ASC")
    return "\n".join(lines)
