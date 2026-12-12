"""Regenerate the three interface comparisons and check their evidence offline."""
from statistics import median

import measure as m
from sequence_report import table, ms

RUNS = ("generated313", "generated315", "projects313")
DIRECT_RAW = ("Direct", "Fast", "Layout")


def load():
    results = {}
    first = {}
    for run in RUNS:
        path = run + ".json"
        data = m.t.read(m.HERE / path)
        m.verify(data)
        m.t.need(data["implementation"] == "CPython"
                 and data["python"].startswith("3." + run[-2:] + ".")
                 and data["group"] == run[:-3], path)
        cases = data["cases"]
        info = {k: v["info"] for k, v in cases.items()}
        m.t.need(info == first.setdefault(data["group"], info), "data changed")
        label = f'[{data["group"]} {data["python"]}]({path})'
        clocks = []
        for i in (0, 1):
            times = {}
            for key, entry in cases.items():
                rows = entry["rounds"][1:]
                m.t.need(len(rows) == 8, "rounds")
                times[key] = {p: median(r["ns"][p][i] for r in rows) for p in m.METHODS}
                times[key]["Raw"] = min(times[key][p] for p in DIRECT_RAW)
            clocks.append(times)
        results[label] = clocks
    return results


def totals(times):
    return {p: sum(row[p] for row in times.values()) for p in (*m.METHODS, "Raw")}


def render(results):
    print("# What does it cost to find the changes?\n")
    print("The [follow-up](PLAN.md) measures prepared inputs. The two input formats split "
          "the methods into separate comparisons. FastIDs, F and Package receive version IDs. "
          "Direct, Fast, Layout, Discover and Groups receive ordinary name-to-value dictionaries. "
          "FastIDs and Fast turn off cycle detection on known acyclic inputs. Layout also "
          "tries to reuse the previous sorted key order. Raw takes the fastest of Direct, Fast "
          "and Layout per stream in hindsight. Discover assigns versions before calling Package. "
          "Groups compares its own group signatures. [Package](../../../docs/snapshots.md) "
          "uses the public standard-library encoder with cycle detection. [F](../F/README.md) "
          "is the original research candidate.\n")
    print("Each cell in the timing tables gives milliseconds. Each stream uses a new encoder, "
          "one excluded warm pass and eight measured rounds with balanced order. We take "
          "each median separately before summing. The first-response clock includes setup. "
          "The full clock also includes that first response, every later reply and release of "
          "the encoder. Git, parsing, constructing inputs, imports and writing to a socket are "
          "outside both clocks. The inputs were known before this comparison.\n")
    for i, name in ((1, "Complete streams"), (0, "First responses")):
        print(f"## {name}\n")
        rows, ratios = [], []
        methods = (*m.METHODS, "Raw")
        for label, pair in results.items():
            times = pair[i]
            sums = totals(times)
            rows.append([label, *(ms(sums[p]) for p in methods)])
            for p in ("Package", "F", "Discover", "Groups"):
                direct = "FastIDs" if p in m.VERSIONED else "Raw"
                wins = sum(r[p] < r[direct] for r in times.values())
                ratios.append([label, p, direct, f"{sums[direct]/sums[p]:.4f}×",
                               wins, len(times)-wins])
        table(["Inputs and Python", *methods], rows)
        print("A ratio above 1 favors the method over the indicated comparison. "
              "A win requires a strictly lower median.\n")
        table(["Inputs and Python", "Method", "Comparison", "Ratio", "Wins", "Losses or ties"],
              ratios)
    print("## Full streams by case\n")
    for label, (_, times) in results.items():
        print(f"### {label}\n")
        table(["Stream", *m.METHODS, "FastIDs / Package", "Raw / Discover"],
              [[k, *(ms(r[p]) for p in m.METHODS),
                f'{r["FastIDs"]/r["Package"]:.2f}×', f'{r["Raw"]/r["Discover"]:.2f}×']
               for k, r in sorted(times.items())])
    print("The [measurement code](measure.py) matches every response to an independent "
          "answer and checks project snapshots against the [saved Git runs]"
          "(../../../labs/history/live/results.json). Offline checks regenerate the "
          "synthetic inputs. Project input reconstruction requires the public Git objects. "
          "The saved project output lengths, hashes and row counts can be checked offline.")


if __name__ == "__main__":
    render(load())
