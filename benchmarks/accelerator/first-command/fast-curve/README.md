# Speedups Curve 1.1.0

[Download](https://github.com/hugolikesC/speedups/releases/tag/curve-v1.1.0) · [Examples](RELEASE.md) · [Timings](RESULTS.md) · [Short report](SUMMARY.md)

[Decision rule](PLAN.md) · [Library](../curve) · [Command](../cmd/curve) · [Original calculation](../../piecewise/command/README.md)

The reader handles the short list of valid tokens directly and switches to general JSON decoding if needed. It counts the opening arrays before reserving storage for a tree. Each expression node either has two children or is a leaf, so k internal nodes imply k+1 leaves. Expressions that use JSON escapes can still use the original decoder. Validation visits both branches. For small comparisons the reader computes the exact points where the decision can change. When a square-root estimate is used, exact integer products correct it on both sides.

The arithmetic takes the difference of the polynomials on the two sides of a cut. The implementation uses coefficients small enough to handle safely with signed words, switches to arbitrary precision for larger totals, and uses the original arithmetic if the coefficient bound fails. See [the earlier selection and tests](../../piecewise/command/kernels/README.md).

## Build in a trusted checkout

Run from this directory using local Go 1.23 or newer and Python 3.10 or newer. No external modules are needed.

```sh
export GOWORK=off GOTOOLCHAIN=local CGO_ENABLED=0 GOPROXY=off
work=$(mktemp -d)
go test ../curve ../cmd/curve
go vet ../curve ../cmd/curve
go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$work/curve" ../cmd/curve
python3 -IBS -bb corpus.py build "$work/bench"
python3 -IBS -bb corpus.py check "$work/bench" --command "$work/curve"
```

The check compares all four combinations of reader and arithmetic on 5,568 inputs with independent reference answers. It exercises escaped input and reads the full ordered output of the batch interface. The separate test program uses the same Go library files with only the package name changed. It exposes internal functions for the experiment. The regular command builds directly against the library.

## Check the published evidence

Run `python3 -IBS -bb audit.py verify` to rebuild every table from the saved observations. It checks the input and answer fingerprints, method order, executable identities for the process tests, and arithmetic behind the comparisons. Fresh observations depend on the machine and should go in a new directory.

```sh
go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$work/original" ../../piecewise/command/main.go
python3 -IBS -bb edges.py "$work/original" "$work/curve"
python3 -IBS -bb examples.py "$work/curve"
for turn in 1 2; do
    for mode in memory alloc single copy batch; do
        if [ "$turn" = 2 ] && [ "$mode" = alloc ]; then continue; fi
        python3 -IBS -bb measure.py "$mode" --turn "$turn" --bench "$work/bench" \
            --original "$work/original" --updated "$work/curve" --dest "$work/$mode-$turn.jsonl"
    done
done
```

The two recorded passes used Python 3.13 and 3.15 respectively. The process tests compare releases 1.0.0 and 1.1.0 built with Go 1.27.5. The initial Python batch control used the 0.28.0 library from the same checkout. The [extra checks](edges.py) cover 96 valid formulas and 48 rejected inputs on both binaries, including 48 batches that must fail without emitting partial output.

To recreate the distribution on the measured system, supply the path to the Go license from the matching installation as the last argument to `python3 -IBS -bb package.py "$work/curve" "$work/release" /path/to/LICENSE`. Packaging requires an exact executable match.
