"""Check HTML semantics, cycle boundaries, first calls and the late edit."""

from collections import Counter
from itertools import permutations
from random import Random
from xml.etree.ElementTree import fromstring

from bench import load, options, schedule
from workload import fresh, render, sidebar


def links(records):
    for data in set(records):
        row = data.decode("utf-8")
        target, label, current = row.split("\t")
        assert current in ("0", "1")
        expected = {"href": target}
        if current == "1":
            expected["aria-current"] = "page"
        element = fromstring(render(row))
        assert element.tag == "a" and element.attrib == expected
        assert element.text == label and not len(element)


def verify(records, methods, named=False):
    expected = list(map(render, fresh(records)))
    first = {}
    for i, raw in enumerate(records):
        first.setdefault(raw, i)
    for label, method in methods.items():
        rows = fresh(records)
        saved = tuple(rows)
        positions = {id(x): i for i, x in enumerate(saved)}
        assert len(positions) == len(rows)
        used = []

        def counted(x):
            used.append(positions[id(x)])
            return render(x)

        actual, calls = method(counted, rows)
        assert type(actual) is list and actual == expected, label
        assert all(type(x) is str for x in actual)
        assert type(calls) is int and calls == len(used)
        assert used == sorted(set(used)) and set(first.values()).issubset(used), label
        assert len(rows) == len(saved) and all(a is b for a, b in zip(rows, saved))
        if label == "dict" or (named and label == "segments"):
            assert calls == len(first)
        if label == "direct":
            assert calls == len(records)


def cutoff(records, pos, methods):
    # A late changed row must be evaluated even if its result is an exception.
    for method in methods.values():
        for error in (ValueError("invalid link"), StopIteration("cutoff")):
            rows = fresh(records)
            positions = {id(row): i for i, row in enumerate(rows)}
            seen = []
            victim = rows[pos]

            def stop(row):
                seen.append(positions[id(row)])
                if row == victim:
                    raise error
                return render(row)

            try:
                method(stop, rows)
            except (ValueError, StopIteration, RuntimeError) as failure:
                assert failure is error or (isinstance(error, StopIteration)
                                            and isinstance(failure, RuntimeError))
                assert seen == sorted(set(seen)) and seen[-1] == pos
                assert set(range(min(48, pos + 1))).issubset(seen)
            else:
                raise AssertionError("failure was skipped")


def check(args):
    batches, methods = load(args)
    exact, edited = batches[0][1], batches[1][1]
    assert len(exact) == len(edited) == 4608 and exact == exact[:48] * 96
    assert len(set(exact)) == 48 and len(set(edited)) == 49
    differences = [i for i, pair in enumerate(zip(exact, edited)) if pair[0] != pair[1]]
    assert differences == [4463]
    pos, = differences
    assert edited[pos] == exact[pos][:-1] + b"1"
    assert edited[pos + 48] == exact[pos]
    assert render(edited[pos].decode()) != render(exact[pos].decode())
    twin = fresh(exact)
    assert all(a == b and a is not b for a, b in zip(twin, fresh(exact)))
    cutoff(edited, 0, methods)
    cutoff(edited, pos, methods)

    if not args.templates_only:
        real = batches[2][1]
        assert len(real) == 729 and len(set(real)) == 54
        menu = [r[:-1] for r in real[:27]]
        assert len({x.split(b"\t")[0] for x in menu}) == 27
        for page in range(27):
            group = real[27 * page:27 * (page + 1)]
            assert [r[:-1] for r in group] == menu
            assert [r[-1:] == b"1" for r in group] == [i == page for i in range(27)]

    try:
        sidebar(b"unverified content")
    except ValueError:
        pass
    else:
        raise AssertionError("the pinned digest was not enforced")
    links([b'path?q="x"&n=1\tA < B & C\t1'])
    for name, records in batches:
        links(records)
        verify(records, methods, named=True)
        print(name, len(records), "ordered outputs checked for each method")

    # Include incomplete cycles, a false first anchor, drift, and a final edit.
    extra = [(), exact[:1], exact[:3], (exact[0],) * 251, exact[13:1030],
             (exact[:8] + exact[:16]) * 20, exact[:100] + exact[101:1200]]
    for n in (7, 8, 127, 128, 129, 513, 1027):
        extra.append(exact[:n - 1] + (edited[pos],))
    for records in extra:
        verify(records, methods)
    orders = list(schedule(methods, 1, Random(17)))
    assert all(set(col) == set(methods) for col in zip(*orders))
    pairs = Counter((a, b) for order in orders for a, b in zip(order, order[1:]))
    assert pairs == Counter(permutations(methods, 2))
    print(len(extra), "boundary batches, edit cutoff and timing order passed")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks.")
    check(options())
