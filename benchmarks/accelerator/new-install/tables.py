"""Render the fresh-install comparison from verified records, with no wheel needed."""
import argparse
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p


def grid(head, rows):
    fields = head.split("|")
    yield "| " + " | ".join(fields) + " |"
    yield "| " + " | ".join(["---"]*len(fields)) + " |"
    for line in rows:
        p.need(len(line) == len(fields), "column count")
        yield "| " + " | ".join(map(str, line)) + " |"
    yield ""


def ms(ns):
    return f"{ns/1_000_000:.5f}"


def outcomes(a, b):
    p.need(len(a) == len(b) == 5, "incomplete case")
    wins = sum(x > y for x, y in zip(a, b))
    ties = sum(x == y for x, y in zip(a, b))
    return [ms(median(a)), ms(median(b)), f"{median(a)/median(b):.5f}",
            f"{wins}/{ties}/{len(a)-wins-ties}"]


def cost(run, comparison):
    if comparison == "all":
        return sum(run[v] for v in p.SETUP) + run["first"]["launch"]
    if comparison == "install":
        return run["install"] + run["first"]["launch"]
    return run[comparison]["launch"]


def groups(pin, records):
    for py in p.BUILDS:
        record = records[py]
        for n, shape in p.CASES:
            matched = [{r["method"]: r for r in block["runs"]}
                       for job, block in zip(pin["jobs"], record["blocks"], strict=True)
                       if (job["n"], job["shape"]) == (n, shape)]
            yield [record["python"], n, shape], matched


def compare(pin, records, reference, comparison, methods):
    for label, rows in groups(pin, records):
        base = [cost(r[reference], comparison) for r in rows]
        for method in methods:
            values = [cost(r[method], comparison) for r in rows]
            yield [*label, method, *outcomes(base, values)]


def launches(pin, records):
    for label, rows in groups(pin, records):
        for method in p.METHODS:
            first = [cost(r[method], "first") for r in rows]
            second = [cost(r[method], "second") for r in rows]
            yield [*label, method, *outcomes(first, second)]


def components(pin, records):
    for label, rows in groups(pin, records):
        for method in p.METHODS:
            values = [row[method] for row in rows]
            setup = [median(v[k] for v in values) for k in p.SETUP]
            launch = [median(v[phase][k] for v in values) for phase in ("first", "second")
                      for k in ("startup", "inner")]
            yield [*label, method, *map(ms, setup+launch)]


def report(pin, records):
    p.need(set(records) == set(p.BUILDS), "both builds required")
    yield "# First reply after installing a local wheel"
    yield ""
    yield ("Each interpreter ran 20 paired jobs in 100 fresh environments. Eighty installed "
           "the wheel. Every method then served the same job again in another interpreter. "
           "The [study plan](PLAN.md) specifies the balanced orders and clock boundaries. "
           "Median times are in milliseconds. Each row uses five seeds.")
    yield ""
    yield ("**A new environment can share warm operating-system caches.** Python, the installer "
           "and the native binary may already have executed. These observations cannot establish "
           "first-ever binary execution or a cold disk.")
    yield ""
    yield f"Package revision `{pin['revision']}`. Registration digest `{p.stamp(pin)}`."
    yield ""
    for py in p.BUILDS:
        rec = records[py]
        pip = next(run["pip"] for run in rec["blocks"][0]["runs"] if run["pip"])
        yield (f"- CPython {rec['python']}, macOS {rec['macos']} arm64, pip {pip}. "
               f"`{rec['wheel']['filename']}` has SHA-256 `{rec['wheel']['sha256']}`.")
    yield ""
    yield "## Is one job worth an installation?"
    yield ""
    yield ("Bare is the direct calculation in an empty environment with no pip or package. "
           "Compare its launch with a local pip installation plus the first launch using "
           "`map_stages` or `map_stages_bundled`. This assumes an environment and installer "
           "are available. All raw catalogue lines differ. Shared repeats the product labels "
           "that remain after removing the unique record identifiers.")
    yield ""
    yield ("Ratios divide the reference median by the method median before rounding. Above one "
           "favors the method. W/T/L counts the method's wins, ties and losses on matching "
           "inputs. Add installation components within each observation before taking medians.")
    yield ""
    head = "Python|Items|Shape|Method|"
    yield from grid(head+"Bare|Install + first|Ratio|W/T/L",
                    compare(pin, records, "Bare", "install", ("Portable", "Bundled")))
    yield "## Including environment and installer creation"
    yield ""
    yield ("Bare pays for a new virtual environment and launch. Each installed arm pays for "
           "the virtual environment, pip bootstrap, offline wheel installation and first launch. "
           "Direct and Keys are controls. Neither requires the wheel for its calculation.")
    yield ""
    yield from grid(head+"Bare total|Method total|Ratio|W/T/L",
                    compare(pin, records, "Bare", "all", p.METHODS[1:]))
    for phase, label in (("first", "First launch after installation"),
                         ("second", "Second launch in the same environment")):
        yield "## " + label
        yield ""
        yield ("Direct, Keys, Portable and Bundled all have the wheel installed. These rows "
               "compare launch to complete reply, including input reading. Installation "
               "and virtual environment creation are outside these times.")
        yield ""
        yield from grid(head+"Direct ms|Method ms|Ratio|W/T/L",
                        compare(pin, records, "Direct", phase, p.METHODS[2:]))
    yield "## Does the second interpreter start and answer faster?"
    yield ""
    yield ("Each launch starts a new interpreter. The first is the reference. Above one "
           "favors the second. The same input file and environment are reused.")
    yield ""
    yield from grid(head+"First|Second|First / second|Second W/T/L", launches(pin, records))
    yield "## Setup and nested intervals"
    yield ""
    yield ("Startup ends when the parent receives an early worker signal. It includes script "
           "parsing and scheduling. Inner begins after input preparation and includes any "
           "Speedups import and computation. Both are nested within launch. Do not add these "
           "intervals or add component medians to reconstruct a combined median. Input reading, "
           "explicit import and method durations remain available in the raw files.")
    yield ""
    yield from grid(head+"Venv|Bootstrap|Install|Startup 1|Inner 1|Startup 2|Inner 2",
                    components(pin, records))


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("records", type=Path, nargs=2)
    choice = cli.add_mutually_exclusive_group()
    choice.add_argument("--out", type=Path)
    choice.add_argument("--check", type=Path)
    args = cli.parse_args()
    pin = p.locked(regenerate=True)
    raw = ("\n".join(report(pin, p.verify(pin, args.records))) + "\n").encode("utf8")
    if args.check:
        p.need(raw == args.check.read_bytes(), "report differs")
        print("Verified report")
    elif args.out:
        with args.out.open("xb") as f:
            f.write(raw)
    else:
        sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit(str(error) if type(error) is ValueError else type(error).__name__) from None
