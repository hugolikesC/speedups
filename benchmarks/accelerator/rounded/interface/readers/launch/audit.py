"""Replay the full calculation study and check the published table."""
from argparse import ArgumentParser
from pathlib import Path
import json
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from time_call import METHODS, GROUPS, MODES, order


def replay(turn):
    rows = (HERE/"measurements"/f"complete-{turn}.jsonl").read_bytes().splitlines()
    number, version, libraries = json.loads(rows[0])
    assert number == turn and tuple(libraries) == METHODS
    left, right = libraries.values()
    assert {k for k in left.keys() | right.keys() if left.get(k) != right.get(k)} == {
        "rounded.py", "accelerator.py", "_conditional.py", "_reserved.py", "_round_fast.py"}
    for files in libraries.values():
        assert all(len(bytes.fromhex(digest)) == 32 for digest in files.values())
    table = {}
    for row, (expected, _, methods) in zip(rows[1:], order(turn), strict=True):
        tag, labels, times = json.loads(row)
        assert tuple(tag) == expected and methods == labels and len(times) == len(labels)
        assert all(type(t) is int and t > 0 for t in times)
        lengths = [median(t for t, m in zip(times, labels) if m == method) for method in METHODS]
        table[tuple(tag[:3])] = tuple(lengths)
    assert len(table) == 216
    return libraries, version, table


def stats(rows, mode, group="ordinary"):
    times = [(a, b) for (m, g, _), (a, b) in rows.items()
             if m == mode and (g == group or (group == "ordinary" and g != "fallback"))]
    assert len(times) == (48 if group == "ordinary" else 24)
    wins = sum(a > b for a, b in times)
    ties = sum(a == b for a, b in times)
    factor = 1000 if mode == "call" else 1000000
    x, y = (mean(xs)/factor for xs in zip(*times))
    return x, y, x/y, wins, ties, len(times)-wins-ties, min(a/b for a, b in times), max(a/b for a, b in times)


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    (one, v1, first), (two, v2, second) = replay(1), replay(2)
    assert one == two
    passes = first, second
    a, b = (stats(rows, "call")[2] for rows in passes)
    c, d = (stats(rows, "empty")[2] for rows in passes)
    e, f = (stats(rows, "prepared")[2] for rows in passes)
    assert min(a, b) >= 1.25 and min(c, d) >= 1.05 and min(e, f) >= 1/1.05
    lines = [
        "# First answer from a rounded formula", "",
        "[Plan](PLAN.md) · [Raw times and source hashes](measurements) · [Reader selection](../RESULTS.md) · "
        "[Grammar comparison](compare.py)", "",
        f"On 48 ordinary formulas, Speedups 0.29.0 took {a:.3f}× and {b:.3f}× as long as the new reader "
        f"to check and finish the sum in memory. From process launch with an empty bytecode directory, "
        f"the ratios were {c:.3f}× and {d:.3f}×. With prepared bytecode they were {e:.3f}× and {f:.3f}×. "
        "The new path met the three criteria for use by default. Every one of the 4,320 timed calls and "
        "1,728 timed launches returned the expected integer.", "",
        "The short reader collects the ten coefficients while reading tokens. It also checks the rounded "
        "line, precedence, input size and arithmetic bounds. It can avoid importing the general parser. "
        "A formula outside its narrower syntax goes to the original reader. In memory the 24 fallback "
        "controls all took longer on both passes. Callers that already have the coefficients can avoid "
        "reading formulas entirely.", "",
        "## Timings", "",
        f"Pass one used CPython {v1} and pass two used {v2} on one Apple Silicon Mac. Rows show mean "
        "times across per-formula medians. Call times use microseconds. Launch times use milliseconds. "
        "Ratios above one favor the new reader. Ordinary combines established and transfer, excluding "
        "the extra-parentheses controls. The first 24 formulas cover 200,000 positions. The 24 transfer "
        "examples use shorter inputs between 8 and 256 positions.", "",
        "| Pass | Cost | Inputs | Original | New | Ratio | Wins / ties / losses | Low | High |",
        "| ---: | --- | --- | ---: | ---: | ---: | --- | ---: | ---: |"]
    for turn, rows in enumerate(passes, 1):
        for mode in MODES:
            unit = "µs" if mode == "call" else "ms"
            for group in ("ordinary", *GROUPS):
                x, y, r, w, t, losses, low, high = stats(rows, mode, group)
                lines.append(f"| {turn} | {mode} {unit} | {group} | {x:.3f} | {y:.3f} | {r:.3f}× | "
                             f"{w} / {t} / {losses} | {low:.3f}× | {high:.3f}× |")
    lines += ["", "## What was checked", "",
              "Both paths use the public rounded_query function. All 20,321 differential examples agreed on "
              "CPython 3.10 through 3.15. The short path read 7,264 directly. The original parser accepted 124 "
              "more and rejected 12,933. Accepted inputs matched all five arguments, including ten coefficients. "
              "Rejected inputs matched the exception class. The checks include arithmetic mutations, syntax "
              "boundaries, ties and cancellation. They give finite evidence only.", "",
              "In-process calls start after import. Every measured child started from a new interpreter and read "
              "the request on standard input. The clock includes launch through exit and capture of all bytes. "
              "Bytecode preparation and installation are outside that interval. The operating system can keep "
              "pages and executables in memory. Three launch pairs per input give a noisy view of small changes, "
              "especially on fallback controls. These measurements compare the two readers on the same job, "
              "with no comparison to a direct loop or an arbitrary program.", "",
              "## Reproduction", "",
              "From this directory supply a checkout of the earlier release in ORIGINAL and the release under test "
              "in SELECTED. Use Python 3.13 and then 3.15 for the timing passes. Verification uses the stored rows.", "",
              "```sh", "python3 -IBS -bb compare.py", "python3 -IBS -bb audit.py verify", 'work=$(mktemp -d)',
              'python3.13 -IBS -bb time_call.py --turn 1 --original "$ORIGINAL" --selected "$SELECTED" --dest "$work/one.jsonl"',
              'python3.15 -IBS -bb time_call.py --turn 2 --original "$ORIGINAL" --selected "$SELECTED" --dest "$work/two.jsonl"',
              "```"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("report", "verify"))
    opts = ap.parse_args()
    text = report()
    if opts.action == "report":
        print(text, end="")
    else:
        assert text.encode("utf-8") == (HERE/"RESULTS.md").read_bytes()
        print("Verified 4,320 calls and 1,728 fresh launches")
