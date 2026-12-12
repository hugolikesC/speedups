"""Check both histories against separate ranking and facet implementations."""

import json

import workload


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def encode(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def expected_matches(seed):
    stock, samples = workload.swatches(seed)
    require(len(stock) == 144 and len(samples) == 60, "inventory")
    require(all(len(p) == 8 and min(p) >= 0 and sum(p) == 64 for p in stock + samples), "bins")

    # Squared norms and dot products, then four successive minima on live SKUs.
    def norm(p):
        return sum(x * x for x in p)

    scores = [[(norm(q) + norm(p) - 2 * sum(a * b for a, b in zip(q, p)), sku)
               for sku, p in enumerate(stock, 1)] for q in samples]
    available = [False] + [True] * len(stock)
    for poll, changes in enumerate(workload.STOCK):
        for change in changes:
            sku = abs(change)
            require(available[sku] != (change > 0), "stock transition")
            available[sku] = change > 0
        rows = {}
        first = (0, 18, 48)[poll // 6]
        for i, q in enumerate(samples):
            choices = [pair for pair in scores[i] if available[pair[1]]]
            hits = []
            for _ in range(4):
                pair = min(choices)
                hits.append({"sku": pair[1], "distance2": pair[0]})
                choices.remove(pair)
            name = f"{workload.TONES[i % 8]} / sample {i + 1:02d}"
            rows[name] = {"histogram": list(q), "matches": hits, "exact": hits[0]["distance2"] == 0}
            if first <= i < first + 6:
                rows["★ " + name] = rows[name]
        yield rows


def expected_facets(seed):
    # One bit per product. OR choices in a group, AND the other groups.
    fields = dict(workload.FACETS)
    products = workload.papers(seed)
    everyone = (1 << len(products)) - 1
    pickup = 0
    masks = {(f, o): 0 for f, options in fields.items() for o in options}
    for row, (product, local) in enumerate(products):
        bit = 1 << row
        if local:
            pickup |= bit
        for f, o in zip(fields, product, strict=True):
            masks[f, o] |= bit

    def stats(mask):
        return {"count": mask.bit_count(), "pickup": (mask & pickup).bit_count()}

    selected = set()
    for click in workload.CLICKS:
        if click is None:
            selected.clear()
        elif click in selected:
            selected.remove(click)
        else:
            require(click in masks, "unknown option")
            selected.add(click)
        filters, limits = {}, {}
        for f, options in fields.items():
            picks = [o for o in options if (f, o) in selected]
            if picks:
                filters[f] = picks
                limits[f] = 0
                for o in picks:
                    limits[f] |= masks[f, o]

        def matching(exclude=None):
            result = everyone
            for f, mask in limits.items():
                if f != exclude:
                    result &= mask
            return result

        rows = {"Results": stats(matching()) | {"filters": filters}}
        for f, options in fields.items():
            rest = matching(f)
            for o in options:
                rows[f"{f} / {o}"] = stats(rest & masks[f, o]) | {"selected": (f, o) in selected}
        yield rows


def check_value(value, owned, depth=0):
    require(depth <= 32, "depth")
    if type(value) is int:
        require(abs(value) <= 10**18, "integer bound")
    elif type(value) in (list, dict):
        # Identity only detects shared mutable storage. Content is checked by exact bytes.
        require(id(value) not in owned, "mutable alias")
        owned.add(id(value))
        if type(value) is dict:
            require(all(type(k) is str for k in value), "property name")
            value = value.values()
        for child in value:
            check_value(child, owned, depth + 1)
    else:
        require(value is None or type(value) in (str, bool), "payload type")


def verify(stream, expected, owned):
    require(type(stream) is list and 12 <= len(stream) <= 36, "snapshot count")
    registry, issued, previous = {}, {}, set()
    total = returns = aliases = 0
    for frame, rows in zip(stream, expected, strict=True):
        require(type(frame) is tuple and len(frame) == 2, "snapshot shape")
        table, values = frame
        for obj in frame:
            require(type(obj) is dict and id(obj) not in owned, "snapshot storage")
            owned.add(id(obj))
        require(30 <= len(table) <= 300 and all(type(k) is str for k in table), "names")
        require(all(type(v) is int and v >= 0 for v in table.values()), "table IDs")
        active = set(table.values())
        require(all(type(v) is int for v in values) and active == set(values), "active IDs")
        aliases += len(table) - len(active)
        returns += len((active & registry.keys()) - previous)
        previous = active
        for version, value in values.items():
            check_value(value, owned)
            raw = encode(value)
            require(registry.setdefault(version, raw) == raw, "changed version")
            require(issued.setdefault(raw, version) == version, "same record reissued")
        expected_bytes = encode([[k, rows[k]] for k in sorted(rows)]) + b"\n"
        actual = encode([[k, values[table[k]]] for k in sorted(table)]) + b"\n"
        require(actual == expected_bytes, "wrong snapshot")
        total += len(actual)
    require(aliases > 0, "no shared record")
    require(returns > 0, "no ID restored after complete absence")
    require(60 * 1024 <= total and 5 * total <= 7 * 1024**2, "stream byte budget")
    return total, returns


def main():
    for seed in (1, 2):
        data = workload.cases(seed)
        require(type(data) is dict and list(data) == ["n-swatch-matches", "n-paper-facets"], "cases")
        owned = set()
        for name, oracle in zip(data, (expected_matches, expected_facets), strict=True):
            size, returns = verify(data[name], oracle(seed), owned)
            print("PASS", seed, name, size, "bytes,", returns, "version returns")


if __name__ == "__main__":
    main()
