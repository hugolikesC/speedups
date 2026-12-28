"""Publish exact matched costs, unprimed observations and all per-job medians."""
import argparse
from math import exp, fsum, log
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from protocol import need, o, s

STATS = ("first", "median")
CONTROLS = "DSOB"
COMPARISONS = ("DN", "ON", "SN", "BN", "PN", "DP", "OP", "SP", "BP", "DO")


def costs(trial, stat):
    """A missing first call invalidates first. Any missing call invalidates median."""
    out = {}
    for arm in p.ARMS:
        samples = [row[order.index(arm)] for order, row in zip(trial["orders"], trial["ns"])]
        if stat == "first":
            out[arm] = samples[0]
        else:
            out[arm] = None if None in samples else sorted(samples)[2]
    available = [out[arm] for arm in "DSO"]
    out["B"] = min(available) if None not in available else None
    return out


def table(header, rows):
    names = header.split("|")
    yield "| " + " | ".join(names) + " |"
    yield "| " + " | ".join(["---"] * len(names)) + " |"
    for row in rows:
        need(len(row) == len(names), "wrong table width")
        yield "| " + " | ".join("—" if x is None else str(x) for x in row) + " |"
    yield ""


def ratio(a, b):
    return f"{a/b:.5f}" if a and b else None


def paired(data, label):
    left, right = label
    return [(d[left], d[right]) for d in data if d[left] and d[right]]


def aggregate(rows):
    if not rows:
        return [0] + [None] * 7
    wins = sum(a > b for a, b in rows)
    ties = sum(a == b for a, b in rows)
    a, b = (sum(x) for x in zip(*rows))
    factors = [x/y for x, y in rows]
    gm = exp(fsum(log(v) for v in factors)/len(rows))
    return [len(rows), a, b, ratio(a, b), f"{gm:.5f}", f"{min(factors):.5f}",
            f"{max(factors):.5f}", f"{wins}/{ties}/{len(rows)-wins-ties}"]


def subset(data, scope, kind, family=None):
    return [row for key, row in data.items() if key.endswith(f".{kind}.{scope}")
            and (family is None or o.FAMILY[key.split(".")[0]] == family)]


def sections(panel):
    for scope in p.SCOPES:
        for kind in o.KINDS:
            for stat, build, data, setup in panel:
                yield [scope, kind, stat, build], subset(data, scope, kind), setup


def projected(pairs, load, build):
    if not pairs:
        return [0] + [None] * 7
    left, right = (sum(col) for col in zip(*pairs))
    return [len(pairs), left, right, ratio(left, right), ratio(left, right + load),
            ratio(left, right + load + build), sum(a > b+load for a, b in pairs),
            sum(a > b+load+build for a, b in pairs)]


def one_use(panel):
    groups = list(sections(panel))
    groups.extend((["all", "both", stat, build], data.values(), setup)
                  for stat, build, data, setup in panel)
    for key, data, setup in groups:
        for arm in "NOP":
            if arm == "P":
                load, compile_ns = setup["P"], 0
            else:
                load, compile_ns = setup[arm]["load"], setup[arm]["build"]
            yield [*key, arm, *projected(paired(data, "D"+arm), load, compile_ns)]


def repeat(panel):
    for scope in p.SCOPES:
        for stat in STATS:
            builds = [data for measure, _, data, _ in panel if measure == stat]
            for arm in "NP":
                for control in CONTROLS:
                    wins = {}
                    for kind in o.KINDS:
                        complete, faster = set(), set()
                        for code in o.CODES:
                            rows = [b[f"{code}.{seed}.{kind}.{scope}"] for b in builds
                                    for seed in p.SEEDS]
                            pairs = paired(rows, control+arm)
                            if len(pairs) == 4:
                                complete.add(code)
                                if all(x > y for x, y in pairs):
                                    faster.add(code)
                        wins[kind] = complete, faster
                    (a, b), (c, d) = (wins[kind] for kind in o.KINDS)
                    yield [scope, stat, control+"/"+arm, f"{len(b)}/{len(a)}",
                           f"{len(d)}/{len(c)}", f"{len(b & d)}/{len(a & c)}"]


def details(panel):
    for tag in p.tags():
        for stat, build, data, _ in panel:
            entry = data[tag]
            best = [a for a in "DSO" if entry["B"] and entry[a] == entry["B"]]
            yield [tag, build, stat, *(entry[a] for a in p.ARMS), "".join(best) or None,
                   *(ratio(entry[a], entry["N"]) for a in "DOSB")]


def report(records, pin):
    p.pair(records, pin)
    panel = [(stat, r["runtime"]["python"], {tag: costs(row, stat) for tag, row in r["jobs"].items()},
              r["setup"]) for stat in STATS for r in records]
    host = records[0]["runtime"]
    yield "# First-frame and complete-job costs"
    yield ""
    yield (f"Two CPython builds on {host['os']} {host['machine']}. The [plan](PLAN.md) uses "
           "99 applications, two new seeds, ordinary and adverse traffic. The first frame is "
           "also in the whole job. A complete run contains 792 cases per interpreter.")
    yield ""
    yield ("D calls the direct Python control. S runs each specialist. O creates a fresh native "
           "integer stream using v0.19.0. P and N call the new portable and native first-job "
           "methods. B is the fastest of D, S and O for that case, chosen after observing costs.")
    yield ""
    yield ("First takes each method's initial call in the case, including all per-job setup. "
           "Median takes the middle of all five observations. The methods get separate application "
           "modules. The library, interpreter, shared input values and operating system can be warm. "
           "These are calls inside a running process. No timing includes process startup.")
    yield ""
    yield ("Costs below are exact sums of matched nanoseconds. Ratios divide the left cost by "
           "the right cost. Above one favors the right method. GM gives equal weight to each case. "
           "Min and Max are individual ratios. W/T/L counts strict wins, ties and losses for the "
           "right method before display rounding.")
    yield ""
    head = "Scope|Traffic|Statistic|Python|Comparison|Pairs|Left ns|Right ns|Sum ×|GM ×|Min ×|Max ×|W/T/L"
    yield "## Primary comparison against direct calls"
    yield ""
    yield ("Start with first-frame N against D. All bindings are ready. The next section "
           "adds the costs of preparing them.")
    yield ""
    yield from table(head, ([*key, "D/N", *aggregate(paired(data, "DN"))]
                            for key, data, _ in sections(panel) if key[0] == "frame"))
    yield "## One-time setup"
    yield ""
    yield ("Each build and load is one observation on this host. N ran before O. "
           "P requires only configuration. [Raw measurements](README.md) include binary hashes.")
    yield ""
    setup_rows = []
    for r in records:
        build, setup = r["runtime"]["python"], r["setup"]
        for arm in "NO":
            row = setup[arm]
            setup_rows.append([build, arm, row["build"], row["load"], row["size"]])
        setup_rows.append([build, "P", 0, setup["P"], None])
    yield from table("Python|Method|Build ns|Load or configure ns|Bytes", setup_rows)
    yield ("Each row models the named mix run once. Ready excludes the one-time cost above. "
           "Load adds it once for a prebuilt file. Build adds both compilation and loading once. "
           "The last two columns count individual cases that would still beat D if charged the "
           "entire stated cost on their own. The all rows combine overlapping prefixes and whole "
           "jobs for the full experiment. These sums are projections from separate observations.")
    yield ""
    yield from table("Scope|Traffic|Statistic|Python|Method|Pairs|D ns|Ready ns|Ready ×|Load ×|"
                     "Build ×|Single wins with load|Single wins with build", one_use(panel))
    yield "## Repeated application wins"
    yield ""
    yield ("Each traffic column requires a strict win on both seeds and both builds. "
           "Both requires all eight comparisons. Denominators count complete applications.")
    yield ""
    yield from table("Scope|Statistic|Comparison|Ordinary|Adverse|Both", repeat(panel))
    yield "## All matched comparisons with libraries ready"
    yield ""
    yield from table(head, ([*key, group[0]+"/"+group[1], *aggregate(paired(data, group))]
                            for key, data, _ in sections(panel) for group in COMPARISONS))
    yield "## Direct against native by application family"
    yield ""
    yield from table(head.replace("Comparison", "Family"),
                     ([scope, kind, stat, build, family,
                       *aggregate(paired(subset(data, scope, kind, family), "DN"))]
                      for scope in p.SCOPES for kind in o.KINDS
                      for stat, build, data, _ in panel for family in o.FAMILIES))
    yield "## Failures and missing comparisons"
    yield ""
    errors = [[r["runtime"]["python"], tag, int(where[0])+1, where[1], error]
              for r in records for tag, row in r["jobs"].items()
              for where, error in sorted(row["errors"].items())]
    if errors:
        yield ("A failed first call leaves the first comparison missing. Any failed round "
               "leaves that method's median missing. B requires all three controls.")
        yield ""
        yield from table("Python|Case|Round|Method|Reason", errors)
    else:
        yield "All scheduled calls returned the expected complete answer and left the input unchanged."
        yield ""
    yield "## Every case"
    yield ""
    yield ("The case identifies application, seed, traffic and scope. B lists all tied fastest "
           "controls. A dash indicates missing data.")
    yield ""
    yield from table("Case|Python|Statistic|D ns|S ns|O ns|P ns|N ns|B|D/N|O/N|S/N|B/N",
                     details(panel))
    yield "See [reproduction](README.md), [protocol](PLAN.md) and [source lock](sources.json)."
    yield ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs=2, type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    data = "\n".join(report([s.read(path) for path in args.files], p.locked(regenerate=False)))
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(data)
    else:
        sys.stdout.buffer.write(data.encode("utf-8"))


if __name__ == "__main__":
    main()
