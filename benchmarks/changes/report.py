"""Audit the original incremental study on three interpreters and render the results."""
import math

import measure
from Q import audit
import tables as t


def groups():
    by_version = {}
    for tag in t.VERSIONS:
        inputs = []
        for split in ("streams", "source"):
            files, runs = t.load(measure.BASE, split, tag, measure.SEEDS, measure.verify)
            inputs.extend(runs)
            by_version[split, tag] = t.comparison(files, runs)
        for split, methods in audit.by_stage(inputs).items():
            group = by_version[split, tag]
            for method, values in methods.items():
                for key, v in group["scores"][method]["Direct"].items():
                    if key == "ties":
                        continue  # The separate audit reports strict wins and no tie field.
                    if isinstance(v, float):
                        t.require(math.isclose(v, values[key], rel_tol=1e-14), f"score {key}")
                    else:
                        t.require(v == values[key], f"count {key}")
    return [by_version[s, tag] for s in ("streams", "source") for tag in t.VERSIONS]


def main():
    data = groups()
    print("""# Which work survives a change?

[The plan](PLAN.md) fixed indexed as the primary method. Its primary score
is Direct GM on the twelve streams and two seeds on CPython 3.15.3.
The other methods are secondary. **E failed a [later correctness
check](check_dashboard.py).** Its original measurements are shown only
for audit. The controls are direct recomputation,
flushing on any effective edit and validating previously observed values.
The two Git streams are supplemental. All medians cover sixteen timed calls
after two warmups. Every call starts cold and materializes the whole stream.
""")
    print(t.DEFINITIONS)
    t.summary(data, "indexed")
    print("The stream tables show indexed as the focus and include the time for E.\n")
    for group in data:
        t.detail(group, "indexed", ("E",))


if __name__ == "__main__":
    main()
