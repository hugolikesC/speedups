"""Check the complete field logs and regenerate every reported group."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import replay, METHODS, SETTINGS, NAMES, LENGTHS

VERSIONS = ("313", "315")
PASSES = (1, 2)
TITLES = {"call": "In memory", "empty": "Launch, empty", "prepared": "Launch, prepared"}


def group(rows, method):
    plain = sum(r["original"] for _,r in rows)
    other = sum(r[method] for _,r in rows)
    sign = Counter((r[method] < r["original"]) - (r[method] > r["original"]) for _,r in rows)
    low, key = min((r["original"]/r[method], key) for key,r in rows)
    return dict(plain=plain, other=other, ratio=plain/other, extra=(other-plain)/(1000*len(rows)),
                spread=f"{sign[1]}/{sign[0]}/{sign[-1]}", low=f"{low:.4f}× ({key})")


def collect():
    versions, groups = {}, {}
    for version in VERSIONS:
        for turn in PASSES:
            head, data = replay(version, turn)
            assert head["python"] == versions.setdefault(version, head["python"])
            for mode in SETTINGS:
                for n in LENGTHS:
                    rows = [(name, data[mode,name,n]) for name in NAMES]
                    groups[version,turn,mode,n] = rows
    assert len(groups) == 24 and all(len(rows) == 24 for rows in groups.values())
    for turn in PASSES:
        for n in LENGTHS:
            choices = {tuple((name, row["before"], row["route"]) for name,row in groups[v,turn,m,n])
                       for v in VERSIONS for m in SETTINGS}
            assert len(choices) == 1
    return versions, groups


def tables(versions, groups):
    out = ["# Everyday programs on a first call", "",
           "Ratios divide the sum of the 24 original medians by the corresponding sum for each alternative. "
           "A gain requires at least 1.10× in both passes before rounding for a given version, size and boundary. "
           "Each pass has three samples per method per problem. First creates and uses the new wrapper once. "
           "Previous creates and uses the 0.36 wrapper. The specialist is separate code for the particular problem.",
           "", "| Python | Boundary | Size | Method | Pass 1 | Pass 2 | Gain |",
           "| --- | --- | ---: | --- | ---: | ---: | --- |"]
    for v, version in versions.items():
        for mode in SETTINGS:
            for n in LENGTHS:
                for method in METHODS[1:]:
                    ratios = [group(groups[v,t,mode,n], method)["ratio"] for t in PASSES]
                    gain = "Yes" if min(ratios) >= 1.10 else "No"
                    out.append(f"| {version} | {TITLES[mode]} | {n:,} | {method} | "
                               f"{ratios[0]:.4f}× | {ratios[1]:.4f}× | {gain} |")
    out.extend(["", "## Coverage", "",
                "The method names come from the actual inputs. Python versions and timing boundaries selected "
                "the same paths on identical arguments. The job link opens the ordinary source. "
                "The last two columns give the ratio for each pass in the running Python 3.13 interpreter "
                "at size 100,000. The logs contain all sizes and both interpreters.", "",
                "| Job | Size | Previous 1 / 2 | First 1 / 2 | Plain / first | Plain / specialist |",
                "| --- | ---: | --- | --- | ---: | ---: |"])
    for name in NAMES:
        for n in LENGTHS:
            records = [dict(groups["313",t,"call",n])[name] for t in PASSES]
            def methods(key):
                return " / ".join(r[key] for r in records)
            def ratios(key):
                return " / ".join(f'{r["original"]/r[key]:.4f}×' for r in records) if n == 100000 else "—"
            out.append(f"| [{name}](applications/{name}/workload.py) | {n:,} | {methods('before')} | "
                       f"{methods('route')} | {ratios('first')} | {ratios('specialist')} |")
    out.extend(["", "## All costs and losses", "",
                "Times sum per-job medians in milliseconds. Extra is the change from the ordinary program in "
                "microseconds per job. A negative value saves time. W/T/L counts wins, ties and losses against "
                "ordinary Python. Minimum is the lowest plain-to-method ratio, with its application code. "
                "Declined contains jobs where the new wrapper selected the ordinary function. "
                "Empty groups have no entry.", "",
                "| Python | Pass | Boundary | Size | Set | Jobs | Method | Plain ms | Other ms | Ratio | Extra µs | W/T/L | Minimum |",
                "| --- | ---: | --- | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- |"])
    for (v,t,mode,n), rows in groups.items():
        for title, samples in (("All", rows), ("Declined", [(k,r) for k,r in rows if r["route"] == "original"]),
                               ("Accepted", [(k,r) for k,r in rows if r["route"] != "original"])):
            if not samples:
                continue
            for method in METHODS[1:]:
                stats = group(samples, method)
                out.append(f"| {versions[v]} | {t} | {TITLES[mode]} | {n:,} | {title} | {len(samples)} | {method} | "
                           f"{stats['plain']/1e6:.4f} | {stats['other']/1e6:.4f} | {stats['ratio']:.4f}× | "
                           f"{stats['extra']:+.2f} | {stats['spread']} | {stats['low']} |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("write", "verify"))
    args = parser.parse_args()
    text = tables(*collect())
    dest = HERE / "TABLES.md"
    if args.action == "write":
        dest.write_text(text, encoding="utf-8")
    else:
        assert dest.read_text(encoding="utf-8") == text
    print("Checked 4,608 launches and 2,304 in-memory calls on 24 new problems")
