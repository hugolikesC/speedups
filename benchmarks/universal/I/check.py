"""Independent direct and dictionary checks for these three text batches."""

from cases import cases, layout_key, search_key, trim, wrap

if not __debug__:
    raise SystemExit("Run with Python assertions enabled.")


def reuse(fn, items, key):
    cache, values = {}, []
    for item in items:
        k = item if key is None else key(item)
        if k not in cache:
            cache[k] = fn(item)
        values.append(cache[k])
    return values, len(cache)


def check(seed):
    entries = list(cases(seed))
    assert len(entries) == 3
    assert [e[0] for e in entries] == ["i-trim", "i-review-wrap", "i-catalog"]
    for name, fn, make_items, key in entries:
        first, second = make_items(), make_items()
        assert type(first) is list and first is not second and first == second
        # Keep both batches alive to check the identity of equal payloads.
        payloads = [x[1] if type(x) is list else x for x in first + second]
        assert len(set(map(id, payloads))) == len(payloads)
        assert all(a is not b for a, b in zip(first, second))
        expected = [fn(x) for x in first]
        values, calls = reuse(fn, second, key)
        assert expected == values and first == second == make_items()
        assert all(v is None or type(v) is str for v in values)
        if name == "i-trim":
            assert calls == len(first) == 2048
        elif name == "i-catalog":
            assert len(first) == 768 and calls == 64
        else:
            assert len(first) == 384 and 1 < calls < len(first)
            for (_, body, width), value in zip(first, values):
                if not body.split():
                    assert value is None
                else:
                    assert value.startswith("- ") and value[2:].split() == body.split()
                    assert all(len(line) <= width for line in value.splitlines())
        print(name, "direct", len(first), "with reuse", calls)


if __name__ == "__main__":
    assert trim("  keep indentation \t ") == "  keep indentation"
    assert search_key(" Café\u00a0/ Édition d'été ".encode()) == "cafe edition d ete"
    assert wrap([10, " \t", 30]) is None
    a, b = [1, "one two three", 9], [2, "one two three", 15]
    assert layout_key(a) != layout_key(b)
    assert wrap(a) == "- one two\n  three" and wrap(b) == "- one two three"
    check(17)
    check(913)
