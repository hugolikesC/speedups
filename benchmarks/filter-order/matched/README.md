# How much does the loop matter?

[A](../A/order.py) was selected before the original final cases were opened. Its main scan uses nested built-in filters. The original control used a short-circuit comprehension. This follow-up keeps A primary and [B](../B/order.py) secondary. Both run unchanged. It revisits the same six final batches and three source searches, so it supplies a matched comparison on known inputs.

Each round includes 14 methods. **C123** calls predicates 1, 2 and 3 in order in the [original comprehension](../controls.py). **N123** binds the same three locals and returns `list(filter(third, filter(second, filter(first, rows))))`. The innermost filter runs first. Both loops also run in all five other orders. Each pair must visit the same predicate slots on each row.

## Read the comparison

* **C123/N123** changes only the loop. The six paired ratios show whether that effect depends on order.
* **N123/A** compares A to a fixed order using its main loop style. This includes order choice, sampling, timing, splitting the scan and building the result. Those costs cannot be separated from one another by these ratios.
* **N123/N\*** gives the available speedup from choosing the fastest nested order per case with hindsight. **N\*/A** compares A to that time. Multiplying both by C123/N123 recovers C123/A. For B the corresponding fixed style is C.

Ratios use medians of full calls. Above one favors the denominator. Geometric means weight cases equally. Ratios of summed medians estimate one run of each case. Final and source results, interpreters and seeds remain separate. Hindsight choices take minima of case medians, never individual rounds.

## Reproduce from the repository root

Python 3.10 or later suffices for checks and reporting. Rebuilding [source inputs](../source.py) for timing also needs Git and the named earlier revision locally. The runner uses the original two seeds and CPython 3.10, 3.13 and 3.15. Run serially on a quiet machine.

```sh
p=benchmarks/filter-order/matched
python3 -B "$p/check.py"
out=$(mktemp -d)
for py in python3.10 python3.13 python3.15
do
  for seed in 431203 913439
  do
    PYTHONHASHSEED=280173 "$py" -B "$p/followup.py" --seed "$seed" --output-dir "$out/raw" || exit 1
  done
done
python3 -B "$p/followup.py" --verify "$out/raw/cpython-3.10-431203.json"
python3 -B "$p/report.py" --raw "$out/raw" --csv "$out/cases.csv" > "$out/RESULTS.md"
```

Omit `--output-dir` for JSON on standard output. Existing run files are protected against overwrite. The report defaults to the adjacent `raw/` folder. The CSV contains one row per case and method, including the three untimed audit counts.

The runner reuses [study.measure](../study.py). Two warmups precede two randomized rotation cycles per case. Each method fills each position once per cycle, giving 28 timed calls. One seeded order stream covers the final cases followed by the source cases. Repeated inputs can warm caches. Position balance does not balance every predecessor. The two cycle estimates are sensitivity checks.

The original eligibility suites, position audits and identity checks run outside timing. The runner also checks row contents and all eight truth patterns. Each fixed pair must have the expected prefix counts. Each automatic method must have enough calls to witness every rejection. Audit wrappers can change adaptive decisions, so counts describe the audit pass only. The report rechecks the schedule, half-nanosecond medians and input and truth digests across interpreters. It needs no Git history.
