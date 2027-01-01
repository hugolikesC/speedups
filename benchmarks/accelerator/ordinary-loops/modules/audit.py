"""Verify every source sample, decision, schedule, answer and duration in this study."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_selection
import excerpts
import screen
from measure import BOUNDARIES, NAMES, SIZES, plan, reference, replay


VERSIONS = ("313", "315")
TURNS = (1, 2)
MODES = {"call": "In memory", "empty": "Launch, empty", "prepared": "Launch, prepared"}
SCALE = {"single":"Single", "ordinary":"16 KiB", "large":"192 KiB"}


def checks():
    jobs, targets, results = excerpts.run()
    assert jobs == 282 and targets == 159
    assert sum(r["absent"] > 0 for r in results) == 13
    for name, counts in zip(NAMES, results, strict=True):
        scores = [counts[x] for x in ("hit", "miss", "declined", "absent", "different", "wrong", "invalid")]
        row = f"| [{name}](candidates/{name}/reader.py) | " + " | ".join(map(str, scores)) + " |"
        assert row in (HERE / "EXCERPTS.md").read_text(encoding="utf-8").splitlines()
    assert screen.tables() == (HERE / "SCREENING.md").read_text(encoding="utf-8")
    tested = check_selection.run()
    for group, total, match, reject in (("cases", 282, 133, 123), ("holdout", 235, 106, 109)):
        counts = tested[group]
        assert sum(counts.values()) == total
        assert counts["matched"] == match and counts["rejected"] == reject
    assert [(i,size,seq[::-1]) for i,size,seq in reversed(plan(1))] == plan(2)


def collect():
    versions, groups = {}, {}
    expected = {t:reference(t) for t in TURNS}
    for v in VERSIONS:
        for t in TURNS:
            version, rows = replay(v,t,expected[t])
            assert versions.setdefault(v,version) == version
            for mode in BOUNDARIES:
                for size in SIZES:
                    batch = {key:rows[mode,size,key] for key in NAMES}
                    counts = Counter(row["position"] for row in batch.values())
                    assert counts == ({"only":24} if size == "single" else {"start":8, "middle":8, "end":8})
                    assert [key for key,row in batch.items() if row["route"] == "original"] == ["R"]
                    groups[v,t,mode,size] = batch
    return versions, groups


def stats(batch, source="previous"):
    a = sum(r[source] for r in batch.values())
    b = sum(r["selected"] for r in batch.values())
    signs = Counter((r[source] > r["selected"])-(r[source] < r["selected"]) for r in batch.values())
    low, label = min((r[source]/r["selected"],key) for key,r in batch.items())
    return a/1e6, b/1e6, a/b, f"{signs[1]}/{signs[0]}/{signs[-1]}", f"{low:.4f}× ({label})"


def tables(versions, groups):
    out = ["# Reading one function in a larger file", "",
           "Each row contains the same 24 questions at 200,000 positions. Single contains only the function. "
           "The other labels give the minimum size of neighbouring source. Ratios divide the sum of the "
           "baseline medians by the sum for a new wrapper. Each median uses three shuffled samples. "
           "A gain requires at least 1.10× before rounding on both passes against 0.37 at the same boundary. "
           "The plain function has no wrapper. Both wrappers declined R in every group.", "",
           "| Python | Boundary | File | 0.37 / new, pass 1 | Pass 2 | Gain | Plain / new, pass 1 | Pass 2 |",
           "| --- | --- | --- | ---: | ---: | --- | ---: | ---: |"]
    for v in VERSIONS:
        for mode in BOUNDARIES:
            for size in SIZES:
                ratios = [stats(groups[v,t,mode,size], base)[2]
                          for base in ("previous", "plain") for t in TURNS]
                win = "Yes" if min(ratios[:2]) >= 1.10 else "No"
                a,b,c,d = ratios
                out.append(f"| {versions[v]} | {MODES[mode]} | {SCALE[size]} | {a:.4f}× | {b:.4f}× "
                           f"| {win} | {c:.4f}× | {d:.4f}× |")
    out.extend(["", "## Costs, losses and placement", "",
                "Times are sums of per-job medians in milliseconds. The first row for each group uses all "
                "24 functions. The following rows separate shortcut use from the ordinary calculation, then "
                "give the three positions in files with neighbouring definitions. W/T/L compares the new "
                "reader with 0.37 for wins, ties and losses. Minimum gives the lowest 0.37 to new ratio and "
                "the code of the function. The new source reader can still help locate a function that "
                "eventually declines the arithmetic shortcut.", "",
                "| Python | Pass | Boundary | File | Group | Jobs | Plain ms | 0.37 ms | New ms | 0.37 / new | W/T/L | Minimum |",
                "| --- | ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |"])
    for (v,t,mode,size), batch in groups.items():
        for label in ("All","Shortcut","Ordinary","start","middle","end"):
            subset = {k:r for k,r in batch.items() if label == "All" or label == r["position"]
                      or label == ("Ordinary" if r["route"] == "original" else "Shortcut")}
            if not subset:
                continue
            old,new,ratio,wins,low = stats(subset)
            plain = stats(subset, "plain")[0]
            out.append(f"| {versions[v]} | {t} | {MODES[mode]} | {SCALE[size]} | {label} | {len(subset)} "
                       f"| {plain:.4f} | {old:.4f} | {new:.4f} | {ratio:.4f}× | {wins} | {low} |")
    return "\n".join(out)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("write", "verify"))
    args = parser.parse_args()
    checks()
    content = tables(*collect())
    file = HERE / "TABLES.md"
    if args.action == "write":
        file.write_text(content, encoding="utf-8")
    else:
        assert file.read_text(encoding="utf-8") == content
    print("Checked 517 locations, 21,600 screening samples, 5,184 launches and 2,592 in-memory calls")
