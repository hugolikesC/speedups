# Exact rounded totals in Go

[Recorded results](RESULTS.md) · [Plan](PLAN.md) · [Selected method](solvers/solve_BO.go) · [Python derivation](../README.md)

The 24 Go methods receive validated input. Each returns a fresh arbitrary-precision integer. This study measures arithmetic only. BO represents small values as signed machine integers and switches to a larger integer when a product or sum could exceed its local bound. It sums weighted strips and swaps their axes at each reduction. The candidate has a small-input path and a scalar route for small unweighted counts. [CI](solvers/solve_CI.go) was faster in the largest length group in both passes.

Use Python 3.10 or newer and a local Go toolchain in a trusted checkout. The first command builds in a temporary directory with no external dependencies. The Python reference corpus checks values before timing. The [additional cases](edges) exercise cutoffs, cancellation, near-horizontal and negative slopes and large powers after the initial comparison. They are excluded from the ranking.

```sh
work=$(mktemp -d)
python3 -IBS -bb corpus.py build "$work/bench"
python3 -IBS -bb corpus.py check "$work/bench"
python3 -IBS -bb edgecheck.py "$work/bench"
python3 -IBS -bb audit.py verify
```

For a fresh timing run, use empty output paths. Passes one and two measure elapsed time and pass zero counts allocations. The saved binary was built with Go 1.27.5. Python 3.13 controlled the first timing and allocation runs. Python 3.15 controlled the reverse timing pass.

```sh
for turn in 1 2 0; do
    python3 -IBS -bb trials.py "$work/bench" --turn "$turn" --dest "$work/go-$turn.jsonl"
done
```

The [initial checks](corpus.py) covered 4,440 problems per method. Another 576 boundary inputs matched both independent interpolation and the selected Python method. Each solver's previous returned integer must survive a new call. Every recorded timing also compares the full integer with the reference.
