# Paired timing comparisons

Use Python 3.10 or newer. Run `python3 -B check.py` for synthetic checks, including an exact enumeration of paired round draws.

```python
from stats import summarize

times = {
    "a": {"direct": [19, 20, 21], "index": [1, 1, 2], "trial": [4, 3, 5]},
    "b": {"direct": [3, 1, 2], "index": [9, 10, 11], "trial": [3, 4, 5]},
}
report = summarize(times, ["direct", "index"], ["trial"])
trial = report["candidates"]["trial"]
assert trial["direct"]["sum_ratio"] == 22 / 8
assert trial["strongest_fixed"]["sum_ratio"] == 11 / 8
assert trial["best_per_case"]["sum_ratio"] == 3 / 8
```

Each list contains positive finite nanosecond durations in chronological round order. A position must identify the same round for every method in its case. Different cases may have different round counts. Supply distinct method names with `direct` first among baselines. Unrequested methods are ignored. Missing or unpaired requested timings raise `ValueError`.

## Reading the report

A speed ratio divides the baseline median by the candidate median. Above 1 means faster. `strongest_fixed` chooses one baseline with the smallest sum of case medians. `best_per_case` is an oracle choosing a baseline separately for each case. Both report all ties and select the earliest listed baseline.

- `cases[name]` gives median times, the best baseline and `ratios[candidate][reference]`.
- Each candidate comparison gives the median and geometric mean of case ratios, the smallest ratio and its case, wins, ties, losses and the losing case names. Strict 10% counts require a speed ratio above 1.10 for wins or a reciprocal above 1.10 for losses. Comparisons use exact input values before display rounding.
- `sum_of_medians_ns` charges each case once per method. Its ratio is `sum_ratio`. Long-running cases can dominate this measure even when most individual cases favor a different method.

## Timing uncertainty

The 95% intervals use 2,000 bootstrap draws with local seed 314159. Each draw visits cases in sorted order and resamples rounds with replacement independently by case. Every method within a case uses the same indices. The procedure reselects both baseline winners on each draw. `bootstrap.strongest_fixed_picks` records how often each single baseline won.

Per-case `median_ns_ci95` and `ratio_ci95`, workload `sum_of_medians_ns_ci95` and aggregate ratio `ci95` use nearest-rank percentiles at 2.5% and 97.5%. These describe timing variation on the fixed cases. Few rounds, near ties, serial drift or shared noise across cases can make intervals misleading. One round gives no information about variability. There is no correction for choosing among many candidates.
