"""Check the rankings of full translations and regenerate the comparison."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import NAMES, GROUPS, replay, readers, cases, valid_shape, read
from extra import extra


def stats(rows, group, k):
    vals = [v for (family, _, _), v in rows.items() if family == group]
    assert len(vals) == (72 if group == "initial" else 144)
    ratios = [row["Original"]/row[k] for row in vals]
    a, b = [sum(r[method] for r in vals)/len(vals)/1000 for method in ("Original", k)]
    wins = sum(r > 1 for r in ratios)
    ties = sum(r == 1 for r in ratios)
    return a, b, a/b, wins, ties, len(vals)-wins-ties, min(ratios), max(ratios)


def report():
    if not __debug__:
        raise RuntimeError("enable assertions")
    passes = [replay(1), replay(2)]
    ranking = sorted(NAMES, key=lambda k: stats(passes[0], "initial", k)[1])
    pick = ranking[0]
    a, b = [stats(data, "transfer", pick)[2] for data in passes]
    direct, fallback, rejected = extra(pick)
    cover = {key: {g: 0 for g in GROUPS} for key in NAMES}
    methods = readers()
    for (g, _, _), text, params in cases():
        want = read(text, params)
        for k, function in methods.items():
            got = function(text.strip(" "), params)
            if got is not None:
                assert valid_shape(got) and got == want
                cover[k][g] += 1
    lines = [
        "# Reading a rounded expression without a general parse", "",
        "[Plan](PLAN.md) · [Timings](measurements) · [Screen](screen.py) · [Cross-check](extra.py)", "",
        f"Method [{pick}](solvers/{pick}/reader.py) led on the initial inputs. It "
        f"{'met' if min(a,b)>=1.25 else 'missed'} the translation target. On 144 other application formulas, "
        f"the original reader took {a:.3f}× and {b:.3f}× as long. Times include the parameter checks, translation "
        "and general fallback on a miss. They exclude importing Python code, computing the total and formatting the answer.", "",
        "Passes one and two used CPython 3.13 and 3.15 on one Apple Silicon machine. The second reversed the job "
        "and method orders. Each time is the mean of per-job medians across nine blocks. Ratios above one favor "
        "the selected reader.", "",
        "| Pass | Inputs | Original µs | Selected µs | Ratio | Wins | Ties | Losses | Low | High |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for t, data in enumerate(passes, 1):
        for group in GROUPS:
            original, selected, ratio, wins, ties, losses, low, high = stats(data, group, pick)
            lines.append(f"| {t} | {group} | {original:.3f} | {selected:.3f} | {ratio:.3f}× | "
                         f"{wins} | {ties} | {losses} | {low:.3f}× | {high:.3f}× |")
    lines.extend(["", "## All candidates", "",
        "Direct counts include only instances where the candidate produced a complete tuple. "
        "A fallback uses the original reader after a partial attempt. The timing columns are mean microseconds per job.", "",
        "| Reader | Direct of 72 | Direct of 144 | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for k in ranking:
        cells = " | ".join(f"{stats(data, group, k)[1]:.3f}" for group in GROUPS for data in passes)
        lines.append(f"| [{k}](solvers/{k}/reader.py) | {cover[k]['initial']} | {cover[k]['transfer']} | {cells} |")
    lines.extend(["", "## Correctness and scope", "",
        "All 97,200 timed calls matched the complete five arguments, including the ten weights and signed slope. "
        "The earlier screen covered 3,645 expressions, including 1,838 accepted by the reference. "
        f"On a further 576 examples the selected reader translated {direct} directly and declined {fallback} valid "
        f"forms. The combined reader rejected {rejected} other inputs. The reference agreed on all of them. "
        "These are finite examples of the arithmetic grammar. The partial functions require prior parameter checks "
        "and a complete fallback. Use the public API for ordinary calculations.", "",
        "## Reproduction", "",
        "Use a trusted checkout with Python 3.10 or newer. To repeat timings, use a fresh output path and "
        "the matching interpreter for each pass.", "",
        "```sh", "python3 -IBS -bb screen.py", "python3 -IBS -bb extra.py",
        "python3 -IBS -bb audit.py verify", 'work=$(mktemp -d)',
        'python3 -IBS -bb measure.py --turn 1 --dest "$work/read-1.jsonl"',
        'python3 -IBS -bb measure.py --turn 2 --dest "$work/read-2.jsonl"', "```"])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("report", "verify"))
    if parser.parse_args().mode == "report":
        print(report(), end="")
    else:
        assert report().encode("utf-8") == (HERE / "RESULTS.md").read_bytes()
        print("Verified 97,200 complete translations")
