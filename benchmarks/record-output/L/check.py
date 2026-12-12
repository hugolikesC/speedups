"""Check the snapshot contract, search results and editorial history."""

import json

from workload import cases


def compact(obj):
    return json.dumps(obj, ensure_ascii=True, separators=(",", ":"),
                      allow_nan=False).encode("ascii")


def payload(value, owned, depth=0):
    assert depth <= 32
    kind = type(value)
    if kind in (list, dict):
        # All snapshots are live. Check ownership only, never value equality.
        assert id(value) not in owned
        owned.add(id(value))
        if kind is dict:
            assert all(type(key) is str for key in value)
        for child in value.values() if kind is dict else value:
            payload(child, owned, depth + 1)
    elif kind is int:
        assert abs(value) <= 10**18
    else:
        assert value is None or kind in (bool, str)


def inspect(frames):
    assert type(frames) is list and 12 <= len(frames) <= 36
    owned, previous, returned = set(), set(), set()
    history = {}
    total = 0
    for pair in frames:
        assert type(pair) is tuple and len(pair) == 2
        table, values = pair
        for mapping in pair:
            assert type(mapping) is dict and id(mapping) not in owned
            owned.add(id(mapping))
        assert 30 <= len(table) <= 300
        assert all(type(k) is str and type(v) is int and v >= 0 for k, v in table.items())
        assert all(type(v) is int for v in values)
        current = set(table.values())
        assert current == values.keys()
        returned.update((current & history.keys()) - previous)
        previous = current
        for version, value in values.items():
            payload(value, owned)
            encoded = compact(value)
            assert history.setdefault(version, encoded) == encoded
        total += len(compact([[k, values[table[k]]] for k in sorted(table)]) + b"\n")
    assert returned and 60 * 1024 <= total <= 1.4 * 1024**2
    counts = [len(t) for t, _ in frames]
    names = str(min(counts)) if min(counts) == max(counts) else f"{min(counts)}-{max(counts)}"
    return (f"{len(frames)} frames, {names} names, {total} bytes, "
            f"{len(returned)} IDs restored")


def check_search(frames):
    queries = "ma mar mark market mar mari marina ga gard garden ga gall gallery tra tram tra trai trail"
    results, tables = {}, {}
    previous = set()
    for query, (table, values) in zip(queries.split(), frames, strict=True):
        assert previous.isdisjoint(values)
        previous = set(values)
        assert tables.setdefault(query, table) == table
        distances = [values[v]["walk"]["minutes"] for v in table.values()]
        assert distances == sorted(distances)
        hits = {name: values[v] for name, v in table.items()}
        assert results.setdefault(query, hits) == hits
        for name, row in hits.items():
            area, stop = name.split("/")
            assert row["title"] == f"{stop} · {area}"
            walk = row["walk"]
            assert 2 <= walk["minutes"] <= 20
            assert walk["stepFree"] is None or type(walk["stepFree"]) is bool
            start, end = row["match"]
            assert row["snippet"][:start] == f"Walk {walk['minutes']} min to the "
            assert row["snippet"][start:end] == query

    # Reconstruct each ambiguous search from the two complete-word results.
    pairs = (("mar", "market", "marina"), ("ga", "garden", "gallery"),
             ("tra", "trail", "tram"))
    for prefix, left, right in pairs:
        a, b = results[left], results[right]
        assert results[prefix].keys() == a.keys() | b.keys()
        for name, hit in results[prefix].items():
            options = [x[name] for x in (a, b) if name in x]
            best = min(options, key=lambda x: (x["walk"]["minutes"], x["snippet"]))
            assert hit["snippet"] == best["snippet"] and hit["walk"] == best["walk"]


def check_titles(frames):
    assert len(frames) == 28
    aliases = {"en": ("cafes", "coffee"), "fr": ("cafés", "cafe\u0301s"),
               "ja": ("喫茶店", "kissa")}
    first = frames[0][0]
    for day, (table, values) in enumerate(frames):
        assert table.keys() == first.keys() and len(table) == 132
        assert len(values) == 96
        for name, version in table.items():
            _, lang, area, slug = name.split("/")
            assert values[version].endswith(" — " + area)
            if lang in aliases:
                assert slug in aliases[lang]
                for other in aliases[lang]:
                    assert table[f"/{lang}/{area}/{other}"] == version
        if day:
            changed = 4 if day % 7 < 5 or day in (12, 13) else 0
            assert len(values.keys() - frames[day - 1][1].keys()) == changed
    assert frames[12] == frames[10] and frames[13] == frames[11]


def main():
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks")
    for seed in (1, 2):
        streams = cases(seed)
        frozen = compact(streams)
        assert type(streams) is dict
        assert list(streams) == ["guide-search-snippets", "multilingual-cafe-titles"]
        for name, frames in streams.items():
            print(seed, name, inspect(frames))
        check_search(streams["guide-search-snippets"])
        check_titles(streams["multilingual-cafe-titles"])
        replay = cases(seed)
        assert compact(replay) == frozen == compact(streams)
    print("Both seeds passed.")


if __name__ == "__main__":
    main()
