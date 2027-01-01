"""Exploratory comparison of the two functions already supplied per question."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import varied as study


def contrast():
    page = ["# Which version of a calculation exposes a loop?", "",
            "This comparison was added after observing the method choices. "
            "Each submission already included a main solution and a small example checker. "
            "Only the main solution was entered in the timed study. No code was rewritten here.", "",
            "Each cell gives the decision on both input seeds, separated by a slash if they differ. "
            "At size 1,000 we also compared all answers to direct execution of both functions. "
            "At 100,000 we only queried method selection. The checker was designed for small inputs. "
            "A selected method is no evidence of a timing gain.", "",
            "| Question | Main 1,000 | Check 1,000 | Main 100,000 | Check 100,000 |",
            "| --- | --- | --- | --- | --- |"]
    counts = Counter()
    for index, name in enumerate(study.NAMES):
        _, app = study.load(name)
        both = [app["total"], app["check"]]
        line = [f"[{name}](applications/{name}/workload.py)"]
        for n in (1000, 100000):
            results = []
            for seed in study.SEEDS:
                args, original = study.arguments(app, seed + index, n)
                pair = [study.route(fn, args, {}) for fn in both]
                if n == 1000:
                    values = [fn(*args) for fn in both]
                    values.extend(study.Accelerator(verify=True).run_loop(fn, *args) for fn in both)
                    assert all(type(v) is int and v == values[0] for v in values)
                assert study.encode(args) == original
                results.append(pair)
            for who, entries in zip(("Main", "Check"), zip(*results)):
                if all(entry != "original" for entry in entries):
                    counts[n, who] += 1
                line.append(" / ".join(dict.fromkeys(entries)))
        page.append("| " + " | ".join(line) + " |")
    page += ["", "## Programs with a shortcut on both seeds", "",
             "| Size | Main | Check |", "| ---: | ---: | ---: |"]
    for n in (1000, 100000):
        page.append(f"| {n:,} | {counts[n,'Main']} | {counts[n,'Check']} |")
    return "\n".join(page) + "\n"


def verify(write=False):
    path = HERE / "REPRESENTATION.md"
    text = contrast()
    if write:
        path.write_text(text, encoding="utf-8")
    else:
        assert path.read_text(encoding="utf-8") == text
    print("Verified method choices on 24 pairs of solutions and example checkers", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("write", "verify"))
    verify(parser.parse_args().action == "write")
