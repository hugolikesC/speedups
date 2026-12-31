# Speedups Ranges

[Download Speedups Ranges](https://github.com/hugolikesC/speedups/releases/tag/ranges-v1.0.0) · [Short report](SUMMARY.md)

Read an integer formula with up to five nested loops, compute its exact sum, and exit. Earlier loop indices may appear in later upper limits. See the [command and examples](RELEASE.md), [fixed comparison](DESIGN.md), [selection on familiar formulas](SCREEN.md), [results](RESULTS.md) and [reproduction instructions](REPLAY.md).

Across 96 reserved jobs the installed Python solver took 4.38× and 3.88× as long in total. On 24 questions of about 25,000 terms each, direct Python loops took 4.59× and 4.13× as long. The second compiled solver slightly outperformed the selected solver overall on both passes. All 8,160 timed commands returned the exact answer.

The [selected implementation](engines/AY/README.md) eliminates the innermost loop first. It represents powers by short integer indices and substitutes exact polynomial sums. Each new limit can mix several earlier variables. The [second method](engines/R/README.md) provides a general compiled alternative. Both use the same [reader](schema/parse.go) and require no saved plans.
