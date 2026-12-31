# Summing one to sixteen positions

[Short report](SUMMARY.md) · [Results](RESULTS.md) · [Verification](audit.py) · [Full-length arithmetic](../RESULTS.md) · [Checked interface](../../conditional-sums/RESULTS.md)

The 0.28.0 calculation finds integer intervals on which a branch is true. For one or two positions it can cost less to examine the positions directly. This experiment compares 24 short-range methods with the released calculation and with a straightforward interpreter. Give each method an already validated tree. All 24 methods must return an exact signed sum for every supported expression and each length from zero through sixteen. They are research code. The public method continues to use its full-length solver.

## Measurements

The first family uses 24 earlier [typed applications](../applications). The second uses 24 [applications with ordinary expressions](../../conditional-sums/new). Both were public before timing. The second group is a transfer test on different formulas, with source parsing completed before the clock starts. Select on the first family on the first pass, by the smallest sum of job medians and then by code. Compare both a single selection for all lengths and one choice per length. Include every result on the other family.

Each family uses lengths 1, 2, 4, 8 and 16. The selected overall candidate was [CJ](python/CJ/README.md). It passes only the active index values to each branch and can operate directly on totals for additions. On the other family the released kernel took 1.398 and 1.336 times as long overall. At length two, [D](python/D/README.md) stood out. The kernel took 2.299 and 2.180 times as long. D won 24 of 24 comparisons on the first pass and 23 of 24 on the second. The result at length two gives no guarantee for longer sequences.

## Two positions including validation

The [follow-up](PAIRS.md) tests the two previous selections on [72 new boundary cases](edges). It also checks the simpler option of calling the released point evaluator twice. The 0.28.0 public method took 1.462 and 1.516 times as long overall as D with the same full validation. D lost one and two cases. Removing validation from both sides made the difference larger. These are calls in an existing process. The results do not measure launch times.

```sh
python3 -IBS -bb pairs.py verify
python3.13 -IBS -bb pairs.py measure --turn 1 --dest local-pairs-1.jsonl
python3.15 -IBS -bb pairs.py measure --turn 2 --dest local-pairs-2.jsonl
```

## Run the checks

From this directory in a trusted checkout, the first command checks each of 26 methods against 1,776 cases. The second verifies the 62,400 measured calls. The remaining commands repeat the two passes in new files.

```sh
python3 -IBS -bb audit.py check
python3 -IBS -bb audit.py verify --inputs
python3.13 -IBS -bb audit.py measure --turn 1 --dest local-1.jsonl
python3.15 -IBS -bb audit.py measure --turn 2 --dest local-2.jsonl
```

Both recorded passes ran on one Apple Silicon Mac. The first used CPython 3.13 and the second 3.15. Each job had five shuffled blocks. The second pass reversed both orders. These short calls can be sensitive to processor state and clock precision. They omit parsing, validation, imports and application setup.
