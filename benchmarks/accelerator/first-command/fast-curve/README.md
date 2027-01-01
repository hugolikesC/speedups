# Speedups Curve 1.1 candidate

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
