# Independent audit of three-condition filter timings

The checker uses Python 3.10 or later and the standard library. It reads JSON only. Run these commands from the parent study directory.

```sh
python3 -B review/check_audit.py
python3 -B review/audit.py
python3 -B review/audit.py selection.json
python3 -B review/audit.py final.json
```

Use `--metadata DIR` for a separate directory containing `plan.json` and `eligibility.json`. With no positional argument the checker verifies the eligibility record alone. A final or source run also needs the original `selection.json` and `selected.json` in that directory. Their byte digests matter. Each run is checked separately, including repeat seeds.

## What the ratios mean

Let M(c,k) be method k's median duration in case c. The equal-case score for k relative to original order 123 is the geometric mean of M(c,123)/M(c,k). Larger is better. Ranking uses exact rational products before taking any root. The numerator is common to all competitors, so this gives the same ranking as minimizing the product of doubled medians. Exact ties go to the lexicographically first label. The pilot competes alongside the other automatic methods.

`top` is the best automatic score in the file. On a final or source run, `focus` is the original selection winner in `choice`, even when another method wins on that file. On selection runs `focus` is the current winner. The comparisons use order 123, the strongest single fixed order in the file and the fastest fixed order separately in each case. The last two use hindsight. Wins, ties and losses count cases.

`sum_ratio` divides sums of case medians. It estimates the relative cost of doing each batch once. The distinction matters. For synthetic reference medians (10, 10, 1000) and policy medians (5, 5, 1500), the geometric score is 1.387 while the ratio of sums is 0.675. The policy wins two cases but adds time overall.

## Checks and limits

* The checker matches the eligibility partition and audit sizes, recorded Python version, source digest maps, seed, case grouping, method set, positive integer times and selection lock. It rejects duplicate JSON keys. It trusts the supplied plan and eligibility source digests. It never opens code or data paths listed in a record. Source provenance and the actual execution environment require separate verification.
* Each rotation cycle must use every method exactly once per round and every position once per method. A separate shuffle implementation reconstructs the schedule, including discarded warmups. Cycle and family scores show sensitivity. Reused batches and repeated predecessors limit independence. Position balance alone cannot eliminate carryover effects.
* The six fixed orders determine P(S), the number of rows passing all conditions in subset S. Subtracting supersets gives the eight exact truth-pattern counts. All must be nonnegative. For m matches and reported slot totals t, a set S of slots can hold at most the sum of tᵢ − m over i in S rejection witnesses. At least P(complement of S) − m rejects need a witness there. The seven subset inequalities are also sufficient for aggregate feasibility by the capacitated marriage theorem. Assign one false slot per rejected row, then fill any extra calls in unused positions of each slot. This relies on allowing further evaluations after a rejection.
* The pilot evaluates all three slots on the first min(96,n) rows. For a possible suffix order, the count reaching each later slot determines how many prefix rows passed earlier slots. The checker tests these capacities and the stable placement of slots with zero sampled failures. It cannot reconstruct measured pilot costs.

The eligibility constants describe the published screens. The position screen spans 134 batches and 53,794 positions. Each alias view spans 311 batches with 38,166 positions and 14,097 matches. Each fixed order uses 81,730 calls per view. Summing the per-batch minimum and maximum over the six possible pilot suffix orders bounds the pilot at 98,478 to 105,009 calls per view. Revise these constants if the screens change.

The call totals come from a separate instrumented execution. They cannot certify individual calls during timing, transient mutations or changes inside row objects. The self-test enumerates every legal observation set for truth multisets of one to three rows, compares all 8,716 candidate count triples and tests corrupted synthetic records. Its durations are constructed examples.

During integration the checker gained a separate reader for the decimal scores in the published decision. It recomputes every score, checks the seed and rejects changed scores outside relative tolerance of 10⁻¹². Times and counts must still be integers. The selection rule uses exact products throughout.
