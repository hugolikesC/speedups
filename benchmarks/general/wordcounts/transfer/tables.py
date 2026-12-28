"""Reconstruct the public report from checked, complete, paired records."""
import argparse
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
import records as r
from samples import require


def ratio(pairs):
    if not pairs:
        return "— | — | — | —"
    ratios = [b / a for a, b in pairs]
    wins = sum(a < b for a, b in pairs)
    ties = sum(a == b for a, b in pairs)
    losses = len(pairs) - wins - ties
    gm = math.exp(math.fsum(map(math.log, ratios)) / len(pairs))
    return (f"{len(pairs)} | {wins}/{ties}/{losses} | {gm:.3f} | "
            f"{min(ratios):.3f}–{max(ratios):.3f}")


def minimum(row, refs):
    return min(row[m] for m in refs if m in row)


def render(args):
    dev = t.open_study(args, "development")
    test = t.open_study(args, "test")
    winner = test["winner"]
    refs = (*r.BASE, "Known")
    read = lambda p: r.load(args.records / p)
    training = read("development-313.json")
    choice = t.choose(training, dev)
    tests = [read("test-313.json"), read("test-315.json")]
    for version, data in zip((13, 15), tests):
        t.verify(data, test)
        env = data["runtime"]
        require(data["part"] == 0 and env["python"][1] == version
                and all(env[f] == training["runtime"][f] for f in ("os", "arch"))
                and (version == 15 or env == training["runtime"]), "runtime or part mismatch")

    print("# Ranking identifiers from whole documents\n")
    print(f"Selected **{winner}** on CPython 3.13, using {len(choice['products'])}/33 "
          "eligible entries. The development score uses all six streams. "
          "No transfer result affected selection.\n")
    print(f"The transfer covers {len(test['labels'])}/66 applications and "
          f"{len(test['cases'])}/264 supplied streams per runtime. "
          "Each stream uses setup through release with all answers retained. "
          "First measures setup through one answer. Times below sum independent medians. "
          "Ratios above one favor the method under study. Counts use exact comparisons "
          "before rounding. The range gives minimum and maximum ratios.\n")
    meta = list(test["cases"].values())
    print(f"{sum(x['documents'] for x in meta):,} complete snapshots contain "
          f"{sum(x['bytes'] for x in meta):,} input bytes per pass. "
          f"{sum(x['rank_changes'] == 0 for x in meta)} streams have constant replies and "
          f"{sum(x['rank_changes'] == x['documents'] - 1 for x in meta)} change on every step. "
          "Both extremes remain in the comparison.\n")
    print("The reference takes the fastest median among Direct, Split, Package and "
          "Known where eligible, independently for each stream. This gives a comparison "
          "with hindsight. Direct and Split reuse the previous reply on consecutive "
          "identical inputs. Package performs a full extraction before score updates.\n")
    print("## Development\n")
    print("Entry | Total ms | First ms | Pairs | Wins/ties/losses | Reference GM | Range")
    print("---|---:|---:|---:|---:|---:|---:")
    devrows = [(t.medians(training, k), t.medians(training, k, 1)) for k in t.DEV]
    for name in (*refs, *sorted(choice["products"], key=lambda m: (choice["products"][m],
                                                                  r.ENTRIES.index(m)))):
        if name in dev["failed"]:
            continue
        pairs = [(a[name], minimum(a, refs)) for a, _ in devrows]
        print(f"{name} | {sum(a for a, _ in pairs)/2e6:.3f} | "
              f"{sum(b[name] for _, b in devrows)/2e6:.3f} | {ratio(pairs)}")
    print("\nDevelopment reference GM uses each row as the method under study. "
          "Transfer comparisons below always count the selected entry's wins. "
          "Failures remove the affected pair and remain listed below.\n")

    for data in tests:
        name = ".".join(map(str, data["runtime"]["python"]))
        keys = t.keys(test)
        total = {k: t.medians(data, k) for k in keys}
        first = {k: t.medians(data, k, 1) for k in keys}
        print(f"## Transfer on CPython {name}\n")
        print("Scope | Comparator | Selected ms | Comparator ms | Pairs | Wins/ties/losses | GM | Range")
        print("---|---|---:|---:|---:|---:|---:|---:")
        for profile in ("all", "ordinary", "adverse", "first"):
            table = first if profile == "first" else total
            selected = [k for k in keys if profile in ("all", "first") or k.endswith("/" + profile)]
            for m in (*refs, "Fastest"):
                pairs = [(row[winner], minimum(row, refs) if m == "Fastest" else row[m])
                         for k in selected if winner in (row := table[k]) and (m == "Fastest" or m in row)]
                print(f"{profile} | {m} | {sum(a for a, _ in pairs)/2e6:.3f} | "
                      f"{sum(b for _, b in pairs)/2e6:.3f} | {ratio(pairs)}")
        print("\nPer-stream medians in milliseconds. First gives selected setup through "
              "first answer in microseconds. Fastest ratios include every measured loss. "
              "An em dash marks an unavailable result.\n")
        print(f"Code/seed/profile | Direct | Split | Package | Known | {winner} | First µs | Fastest ratio")
        print("---|---:|---:|---:|---:|---:|---:|---:")
        for k, row in total.items():
            cells = [f"{row[m]/2e6:.3f}" if m in row else "—" for m in (*refs, winner)]
            cells += [f"{first[k][winner]/2e3:.1f}", f"{minimum(row, refs)/row[winner]:.3f}"] \
                if winner in row else ["—", "—"]
            print(k, *cells, sep=" | ")
        print()
    print("## Application key\n")
    for code in r.STREAMS:
        if code in test["labels"]:
            print(f"- {code} — {test['labels'][code]}")
    print("\n## Exclusions and failures\n")
    for title, errors in (("Development", dev["failed"]), ("Transfer", test["failed"]),
                          ("Replies", test["errors"])):
        print(f"- {title} — {len(errors)}")
        for key, why in sorted(errors.items()):
            print(f"  - {key} — {why}")
    print("\nResults depend on the chosen applications, edits, host, process state and interpreter. "
          "Related seeds and profiles share a generator. These are descriptive ratios, "
          "without independent-sample or general speed guarantees.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    t.locations(parser)
    render(parser.parse_args())
