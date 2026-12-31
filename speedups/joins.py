"""First-call grouped counts and weighted totals for a tree of equijoins.

Each row is (weight, key1, key2, key3). Each (parent, a, b) edge joins
the next table's column b to an earlier table's column a. Group by one
column of table zero. The result is a sorted tuple of (label,count,total).
"""
__all__ = ("join_totals", "join_sql", "pack_join", "unpack_totals")


def _edges(edges, group):
    if type(edges) is not tuple or len(edges)>11:
        raise ValueError("expected a tuple with at most 11 edges")
    if type(group) is not int or not 1<=group<=3:
        raise ValueError("invalid grouping field")
    for i, item in enumerate(edges, 1):
        if type(item) is not tuple or len(item)!=3 or any(type(x) is not int for x in item):
            raise ValueError("expected (parent, parent_field, child_field)")
        p, a, b = item
        if not 0<=p<i or not 1<=a<=3 or not 1<=b<=3:
            raise ValueError(f"invalid parent or field at table {i}")


def _tables(tables, edges, group):
    _edges(edges, group)
    if type(tables) is not tuple or len(tables)!=len(edges)+1:
        raise ValueError("expected one table plus one for each edge")
    for rows in tables:
        if type(rows) is not tuple or len(rows)>32768:
            raise ValueError("tables must be tuples with at most 32768 rows")
        for row in rows:
            if type(row) is not tuple or len(row)!=4:
                raise ValueError("a row has one weight and three fields")
            if any(type(x) is not int or not -2147483648<=x<=2147483647 for x in row):
                raise ValueError("expected signed 32-bit integer fields")


def join_totals(tables, edges, group, *, check=True):
    """Return exact counts and sums of products for matching row selections.

    The default checks the shape and all row fields before use. For already
    validated immutable tuples, check=False skips the full input walk.
    The unchecked path expects the same contract. No query state is saved.
    """
    if type(check) is not bool:
        raise TypeError("check must be a bool")
    if check:
        _tables(tables, edges, group)
    return _solve(tables, edges, group)


def join_sql(edges, group):
    """Return a SQLite SELECT for tables t0, t1, ... with w, k1, k2, k3.

    Use only non-NULL integers and ensure each intermediate sum and product
    fits signed 64 bits. This function validates the tree and returns text.
    It does not access a database or inspect data. Use join_totals if bounds
    are uncertain. For other table names, create views with the stated names.
    """
    _edges(edges, group)
    return _query(edges, group)


def pack_join(tables, edges, group):
    """Encode JT01 for the compiled command. Check the conservative 2^120 limit."""
    from struct import Struct
    _tables(tables, edges, group)
    row = Struct("<iiii")
    output = bytearray(b"JT01")
    output.extend((len(tables),group))
    for e in edges:
        output.extend(e)
    bound = 1
    for rows in tables:
        bound *= max(1, sum(max(1,abs(r[0])) for r in rows))
        if bound>1<<120:
            raise OverflowError("too large for the compiled method, use join_totals")
        output.extend(len(rows).to_bytes(4,"little"))
        for r in rows:
            output.extend(row.pack(*r))
    return bytes(output)


def unpack_totals(data):
    """Decode the complete stdout of a successful compiled command."""
    if type(data) is not bytes or len(data)%36 or len(data)>36*32768:
        raise ValueError("invalid result size")
    result = []
    last = -2147483649
    for pos in range(0,len(data),36):
        label = int.from_bytes(data[pos:pos+4], "little", signed=True)
        count = int.from_bytes(data[pos+4:pos+20], "little")
        total = int.from_bytes(data[pos+20:pos+36], "little", signed=True)
        if label<=last or not 1<=count<=1<<120 or abs(total)>1<<120:
            raise ValueError("invalid aggregate")
        result.append((label,count,total))
        last = label
    return tuple(result)


# Selected in benchmarks/accelerator/tree-join/python/BD
def _plain(rows, out):
    result = {}
    lookup = result.get
    for row in rows:
        key = row[out]
        count, total = lookup(key, (0, 0))
        result[key] = count + 1, total + row[0]
    return result


def _one(rows, out, a, left):
    result = {}
    lookup = result.get
    probe = left.get
    for row in rows:
        match = probe(row[a])
        if match is not None:
            key = row[out]
            count, total = lookup(key, (0, 0))
            result[key] = count + match[0], total + row[0] * match[1]
    return result


def _two(rows, out, a, left, b, right):
    result = {}
    lookup = result.get
    first, second = left.get, right.get
    for row in rows:
        x = first(row[a])
        if x is None:
            continue
        y = second(row[b])
        if y is not None:
            key = row[out]
            count, total = lookup(key, (0, 0))
            result[key] = count + x[0] * y[0], total + row[0] * x[1] * y[1]
    return result


def _product(parts, rows=None, column=None, sample=()):
    """Intersect equal-key factors, multiplying each surviving pair once."""
    parts.sort(key=len)
    result = parts[0]
    if rows is not None:
        # A parent can use far fewer distinct keys than the smallest child.
        # Estimate whether a pass to collect those keys is worthwhile.
        estimate = len(rows)
        if sample:
            estimate = estimate * len({row[column] for row in sample}) // len(sample)
        if estimate < len(result):
            needed = {row[column] for row in rows}
            if len(needed) < len(result):
                probe = result.get
                result = {key: hit for key in needed if (hit := probe(key)) is not None}
    for other in parts[1:]:
        probe = other.get
        result = {
            key: (count * pair[0], total * pair[1])
            for key, (count, total) in result.items()
            if (pair := probe(key)) is not None
        }
        if not result:
            break
    return result


def _contract(rows, out, children):
    if not children:
        return _plain(rows, out)
    if len(children) == 1 and children[0][0] != out:
        return _one(rows, out, *children[0])

    # Estimate rejection rates only for larger inputs. A sample changes
    # probe order and optional filtering, never eligibility.
    sample = ()
    if len(rows) >= 128:
        sample = rows[::len(rows) // 16]
        order = sorted((sum(row[a] in table for row in sample), len(table), i)
                       for i, (a, table) in enumerate(children))
        children = [children[i] for _, _, i in order]
        if order[0][0] * 4 <= len(sample):
            a, anchor = children[0]
            rows = [row for row in rows if row[a] in anchor]
            if not rows:
                return {}
    elif len(children) > 1:
        children.sort(key=lambda item: len(item[1]))
    if len(children) == 1:
        return _product([_plain(rows, out), children[0][1]])

    # Preserve the first appearance of each column in probe order.
    columns = {}
    for a, table in children:
        columns.setdefault(a, []).append(table)
    common = columns.pop(out, None)
    sides = []
    for a, parts in columns.items():
        if len(parts) == 1:
            factor = parts[0]
        else:
            factor = _product(parts, rows, a, sample)
            if not factor:
                return {}
        sides.append((a, factor))

    # Only two columns can differ from the outgoing key.
    if not sides:
        result = _plain(rows, out)
    elif len(sides) == 1:
        result = _one(rows, out, *sides[0])
    else:
        result = _two(rows, out, *sides[0], *sides[1])

    # Every row with this output key shares the same remaining multipliers.
    if common and result:
        common.append(result)
        return _product(common)
    return result


def _solve(tables, edges, group):
    if len(tables) == 1:
        result = _plain(tables[0], group)
    else:
        if not all(tables):
            return ()
        pending = [[] for _ in tables]
        for i in range(len(tables) - 1, 0, -1):
            parent, column, out = edges[i - 1]
            factor = _contract(tables[i], out, pending[i])
            if not factor:
                return ()
            pending[i] = None
            pending[parent].append((column, factor))
        result = _contract(tables[0], group, pending[0])
    return tuple((label, *result[label]) for label in sorted(result))


# Selected in benchmarks/accelerator/tree-join/sql/BO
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


def _query(edges, group):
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
