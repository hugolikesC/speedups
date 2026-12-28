"""Render checked medians for the eight complete-page checkers."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
from trial import require


def medians(item):
    """Sum the central two of eight scored nanosecond readings for each method."""
    values = {m: [] for m in t.METHODS}
    for order in item["rounds"][1:]:
        for method, ns in order:
            values[method].append(ns)
    return {m: sum(sorted(column)[3:5]) for m, column in values.items()}


def ratio(a, b):
    return f"{a/b:.4f}"


def table(titles, rows):
    yield "| " + " | ".join(titles) + " |"
    yield "| " + " | ".join(["---"] * len(titles)) + " |"
    for row in rows:
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def regex_rows(values, totals):
    for resolver in t.RESOLVERS:
        a, b = (f"{resolver}/{p}" for p in t.PATTERNS)
        individual = [ratio(item[a], item[b]) for item in values.values()]
        wins = sum(item[b] < item[a] for item in values.values())
        ties = sum(item[b] == item[a] for item in values.values())
        yield (resolver, *individual, ratio(totals[a], totals[b]), f"{wins}/{ties}/{len(values)-wins-ties}")


def combined(values):
    """A constant denominator isolates resolver changes from regex changes."""
    best = min(t.RESOLVERS, key=lambda name: values[f"{name}/Original"])
    fastest = min(t.METHODS, key=values.get)
    method = values["Index/Guarded"]
    return (fastest, best, ratio(values[f"{best}/Original"], method),
            ratio(values["Normal/Original"], method),
            ratio(values["Normal/Guarded"], method))


def section(data):
    env, cases = data["runtime"], data["cases"]
    values = {name: medians(cases[name]) for name in t.CASES}
    totals = {method: sum(item[method] for item in values.values()) for method in t.METHODS}
    rows = [*values.items(), ("Sum", totals)]
    yield f"## CPython {env['python']} on {env['os']} {env['arch']}"
    yield ""
    yield "### Complete passes in milliseconds"
    yield ""
    yield from table(("Tree", *t.METHODS),
                     ((name, *(f"{row[m]/2e6:.4f}" for m in t.METHODS)) for name, row in rows))
    yield "### Original divided by Guarded, holding the resolver fixed"
    yield ""
    yield from table(("Resolver", *t.CASES, "Sum ratio", "Guarded W/T/L"), regex_rows(values, totals))
    yield "### Comparison with the combined Index/Guarded pass"
    yield ""
    yield ("All ratios below divide the indicated control by Index/Guarded on the same tree. "
           "Best Original selects the fastest resolver with the old expression. In the sum row "
           "each name uses one configuration across all trees.")
    yield ""
    yield from table(("Tree", "Fastest of eight", "Best Original", "Best Original ×",
                      "Normal/Original ×", "Normal/Guarded ×"),
                     ((name, *combined(row)) for name, row in rows))
    shapes = ", ".join(f"{name} {cases[name]['components']}/{cases[name]['root_bytes']}"
                       for name in t.CASES)
    yield f"Temporary root depth and byte length · {shapes}."
    yield ""


def render(records, frozen):
    require(bool(records), "at least one recording required")
    for data in records:
        t.verify(data, frozen)
    first = records[0]
    require(len({t.version(d["runtime"]) for d in records}) == len(records), "duplicate build")
    for data in records[1:]:
        require(all(data["runtime"][k] == first["runtime"][k] for k in ("os", "arch")),
                "mismatched hosts")
        t.replay(data, first["cases"])
    yield "# Complete local Markdown link checks"
    yield ""
    yield ("Each pass includes a fresh resolver and regex compilation, traversal, page sorting, "
           "UTF-8 reads, extraction, percent decoding, target checks and ordered results. "
           "All methods must reproduce every page and link in order, including repeated occurrences.")
    yield ""
    keys = ("files", "pages", "page_bytes", "links", "unique", "matches")
    yield from table(("Tree", "Files", "Pages", "Markdown bytes", "Links", "Distinct", "Found"),
                     ((name, *(first["cases"][name]["metadata"][k] for k in keys)) for name in t.CASES))
    yield ("Times are medians over eight balanced rounds after a separate first pass. The sum "
           "adds the three tree medians. Ratios above one favor the denominator. Wins, ties and "
           "losses use exact doubled medians. Names shown for equal fastest times follow method order.")
    yield ""
    for data in records:
        yield from section(data)
    yield ("The three trees share a public project history. OS and directory caches can be warm, "
           "and path depth and interpreter builds can affect performance. The regex implements a "
           "specific extractor. This job excludes repository checks unrelated to local links. "
           "Read the [plan](PLAN.md) and [verification instructions](README.md).")


def report(paths):
    frozen = t.lock()
    data = [t.read(path) for path in paths]
    output = ("\n".join(render(data, frozen)) + "\n").encode("utf-8")
    require(t.lock() == frozen, "source change")
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", nargs="*", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    paths = args.files or [t.HERE / "py313.json", t.HERE / "py315.json"]
    if not args.files:
        require([t.version(t.read(path)["runtime"]) for path in paths] == ["3.13", "3.15"],
                "default file pairing")
    data = report(paths)
    if args.check:
        require(args.check.read_bytes() == data, "report differs")
        print("Report matches")
    else:
        sys.stdout.buffer.write(data)


if __name__ == "__main__":
    main()
