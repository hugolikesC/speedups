"""Run with python3 -B -m examples.accelerator from the source checkout."""
from speedups.accelerator import Accelerator


def stock(item, read):
    # Only the active warehouse affects this item's score.
    warehouse = read("route_" + item)
    return read(warehouse + "_" + item)


def demo():
    engine = Accelerator(verify=True)
    inputs = ("maple", "oak", "pine", "maple", "oak", "pine")
    fields = {
        "route_maple": "west", "west_maple": 70, "east_maple": 130,
        "route_oak": "east", "east_oak": 90,
        "route_pine": "west", "west_pine": 60,
    }
    leaders = engine.watch(stock, fields).then(lambda units: units // 10).top(2)
    for changes, expected in [
        ({}, (1, 4)),
        ({"east_maple": 120}, (1, 4)),
        ({"route_maple": "east"}, (0, 3)),
        ({"west_maple": 200}, (0, 3)),
        ({"east_maple": 80}, (1, 4)),
    ]:
        positions = leaders.apply(inputs, changes)
        assert positions == expected
        work = leaders.stats
        print(f"{work.strategy:>7}   positions {positions}   "
              f"stock calls {work.evaluations}   conversions {work.downstream}")

    # Separately compute a summary from each new version of a document.
    from operator import add
    lines = engine.documents(lambda raw: raw.count(b"\n"), add).then(lambda n: n >= 2)
    assert lines.apply(b"first\nsecond") is False
    assert lines.apply(b"first\nsecond\n") is True

    search = engine.search(r"\bref-(\d+)")
    hits = search.apply(("ref-12", "none", "ref-12"))
    assert hits[0][0].values == ("ref-12", "12")
    assert hits[1] == () and hits[0] == hits[2]
    print(f"\nSearch reused {search.stats.hits} of {search.stats.requests} documents.")
    print("Checks passed. Work counts exclude verification.")


if __name__ == "__main__":
    demo()
