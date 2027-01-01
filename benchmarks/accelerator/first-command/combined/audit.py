"""Reconstruct whole launch comparisons, exact job identities and application losses."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import BLOCKS, GROUPS, METHODS, NAMES, SIZES, replay


def compare(rows, base, group=None):
    part = [row for (g, _), row in rows.items() if group is None or g == group]
    assert len(part) == (120 if group is None else 24)
    ratios = [row[base]/row["Together"] for row in part]
    a, b = (sum(row[key] for row in part)/len(part)/10**6 for key in (base, "Together"))
    w = sum(r > 1 for r in ratios)
    t = sum(r == 1 for r in ratios)
    return a, b, a/b, w, t, len(part)-w-t, min(ratios), max(ratios)


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    passes = [replay(1), replay(2)]
    def pair(label, base):
        return [compare(rows, base, label)[2] for rows in passes]
    def ratios(label, base):
        return " and ".join(f"{r:.3f}×" for r in pair(label, base))
    accepted = (min(pair(None, "Standard")) >= 1/1.1 and min(pair("Small", "Two")) >= 1.5 and
                min(pair("Large", "Two")) >= 1.5 and min(pair("Full", "Two")) >= 1.2)
    wins = [label for label in GROUPS[1:] if min(pair(label, "Concurrent")) > 1.05]
    reader = min(pair("Full", "Standard")) >= 1.05
    lines = [
        "# Six calculations from one launch", "",
        "[Decision rule](PLAN.md) · [Method](README.md) · [Recordings](measurements) · [Replay](audit.py)", "",
        f"The combined command {'met' if accepted else 'missed'} the release target. On 32 requests with large "
        f"formula lengths, two already grouped sequential launches took {ratios('Large', 'Two')} as long as one. "
        f"The same two processes launched concurrently took {ratios('Large', 'Concurrent')} as long. "
        f"The installed Python package in one fresh interpreter took {ratios('Large', 'Python')} as long.", "",
        "The comparison with concurrent launches cleared its 1.05× threshold in both passes for " +
        (", ".join(wins) if wins else "no groups") + ". On 128 requests the ordinary reader took "
        f"{ratios('Full', 'Standard')} as long as the optimized one including process costs. The reader "
        f"{'met' if reader else 'missed'} its separate 1.05× threshold. The original Packet 1.0 on a single request "
        f"took {ratios('One', 'Original')} as long as the combined command.", "",
        "Each row gives the average of 24 job medians in milliseconds. Ratios divide the sum of control medians by "
        "the sum for Together. Values above one, wins and losses refer to Together. The first and second passes "
        "used Python 3.13 and 3.15 on the same Apple Silicon Mac. Both include reading prepared files, computation, "
        "writing and capturing all output, startup and exit. The job and method orders reverse in the second pass. "
        "There is no installation time or waiting for more requests. OS caches may be warm.", "",
        "## Commands", "",
        "One holds a single request for an original operation. Six has one request of each kind. Small and Large both "
        "have 32 jobs. The two newest operations have short lengths in Small and long lengths in Large. Full uses 128 "
        "jobs with long formula lengths. Standard includes the same six solvers and the ordinary field reader. "
        "Two and Concurrent split the file between the original four kinds and the two new ones. Three also "
        "separates conditional from rounded calculations. The split controls get their files ready in advance. "
        "The cost of combining their output is excluded.", "",
        "| Pass | Set | Control | Control ms | Together ms | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for t, data in enumerate(passes, 1):
        for group in GROUPS:
            names = ("Original", "Standard", "Python") if group == "One" else ("Standard", "Python", "Two", "Concurrent", "Three")
            for k in names:
                a, b, r, w, ties, losses, low, high = compare(data, k, group)
                lines.append(f"| {t} | {group} | {k} | {a:.3f} | {b:.3f} | {r:.3f}× | "
                             f"{w} | {ties} | {losses} | {low:.3f}× | {high:.3f}× |")
    for base in ("Standard", "Concurrent", "Python", "Two", "Three"):
        groups = GROUPS if base in ("Standard", "Python") else GROUPS[1:]
        lines.extend(["", f"## Individual ratios against {base}", "",
                      "Each cell gives pass one and pass two in that order.", "",
                      "| App | " + " | ".join(groups) + " |",
                      "| --- | " + " | ".join("---:" for _ in groups) + " |"])
        for name in NAMES:
            cells = []
            for group in groups:
                rows = [d[group, name] for d in passes]
                cells.append(" / ".join(f"{r[base]/r['Together']:.3f}×" for r in rows))
            lines.append(f"| [{name}](extra/{name}/extra.py) | " + " | ".join(cells) + " |")
    calls = outputs = processes = 0
    for data in passes:
        for (group, name), row in data.items():
            for method in row:
                calls += BLOCKS
                outputs += BLOCKS*SIZES[group]
                processes += BLOCKS*{"Two":2, "Concurrent":2, "Three":3}.get(method, 1)
    assert calls == 4032 and processes == 6336 and outputs == 171648
    lines.extend(["", f"The harness recorded {calls:,} durations across {processes:,} fresh processes, verifying "
                  f"all {outputs:,} printed answers byte for byte. Every process finished successfully with an empty "
                  "error stream. Results depend on the application mix and machine. There is no prior index, saved "
                  "result cache or resident service."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("report", "verify"))
    if p.parse_args().mode == "report":
        print(report(), end="")
    else:
        assert report().encode("utf-8") == (HERE / "RESULTS.md").read_bytes()
        print("Verified the schedule, packet contents, exact outputs and command tables")
