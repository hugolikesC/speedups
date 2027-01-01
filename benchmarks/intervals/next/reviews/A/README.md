# Checking edits and repeats in a parts feeder

Run with Python 3.10 or later and two reviewed source files.

```sh
python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY
```

The script loads both implementations and compares each one with a separate calculation over plain records. It checks every reply immediately and after all later edits and clears. Type checks distinguish booleans from integers. Station records and nonempty contributions refuse hashing, comparisons and truth tests. Mutators must return `None`. A mismatch stops the run with a nonzero exit status.

## Ordinary operation

A feeder has 347 stations and a twelve-position dial. A station can advance the dial even when it moves no parts. Each transfer records the absolute station, incoming mode, signed movement and direction. The report includes both end records, the transfer count, net movement and the sum of movements weighted by their one-based transfer numbers. Concatenation shifts the right-hand weights by the left-hand count, so changing order can change the answer.

A commissioning pass and a sweep of batch sizes exercise transition and reply eviction. A reprogrammed station then takes two different paths into a common cycle. One path meets a known route after four visits but needs seven visits to reach the same cycle origin. Requests stop before, at and after that point. Repeated writes change the station again.

For these dial rules, twelve visits suffice to enter a cycle whose length divides twelve. The oracle checks the modes after visits 12 and 24. It sums the remaining visit numbers in each residue class as an arithmetic progression. This permits exact checks through 2⁶³−1 visits without using the evaluator's choice of cycle origin.

## Adversarial preview

The preview retains the first three active transfers. A full left preview can hide changes on its right and return the very same object. Later writes silence the left stations to expose those earlier changes. The input spans seventeen blocks with just one item in the last. The requests also cross cached midpoints, change eight then nine blocks before a full refresh, and revisit a repeated station after disabling it.

## Observed checks per implementation

| Example | Queries | Repeats | Replacements | Clears | Saved replies |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 68 | 1145 | 27 | 2 | 1213 |
| Adversarial | 548 | 4 | 11 | 1 | 552 |

All 1,806 calls per implementation matched. These examples cover two specific reductions. They leave other transition graphs and contribution sizes open. A first nonempty replacement in the reviewed candidate copies the full input to a list even if every supplied object is unchanged. This check makes no runtime or memory measurements.
