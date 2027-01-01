# Speedups Curve 1.1.0

Give Curve a length and a formula. It returns the exact sum across all integer indices from zero up to that length, excluding the endpoint. The command uses no saved index, server or profile. It can skip long stretches of identical decisions, even when a price changes for just one item.

## Try it

The included executable targets Apple Silicon on macOS 13 or newer. It has an ad hoc signature and no Apple notarization. Verify the downloaded archive with `shasum -a 256 -c SHA256SUMS` before extracting. Inside the extracted directory run

```sh
shasum -a 256 -c CHECKSUMS.txt
./speedups-curve examples/orders.json
./speedups-curve examples/lighting.json
./speedups-curve < examples/isolated.json
./speedups-curve examples/trend.json | diff - examples/trend.txt
```

Expect 140, 152, minus four and no differences for the last command. To check six examples, four batches and eleven invalid inputs with Python 3.10 or newer, run `python3 -IBS examples.py ./speedups-curve`.

## Use one process for multiple formulas

Use one complete JSON pair per line. The command accepts one through 128 lines with at most 65,536 bytes per formula, excluding its line ending. Empty lines are invalid. The answers come back one per line in input order. If a formula fails, the command exits with status two and prints no answers. A batch is useful when inputs are already available. Waiting for unrelated work can delay the first result.

```sh
./speedups-curve --version
./speedups-curve --batch examples/together.jsonl | diff - examples/together.txt
./speedups-curve --batch - < examples/together.jsonl
```

## Write a formula

Save the following as a UTF-8 file and pass the path to the command. For standard input, omit the path.

```json
[12, ["if", "<", 0, 1, -10, ["*", 2, "x"], 25]]
```

Each of the first ten items costs twice its index. The final two items cost 25 each. The total is 140. The outer pair holds the length and an expression. The length is between zero and 10¹⁵ inclusive. Use JSON integers without exponents or decimal points. A formula can take any of the following forms.

| Form | Meaning |
| --- | --- |
| `7` | A signed integer of magnitude at most one million |
| `"x"` | The current index |
| `["+", left, right]` | Add two expressions |
| `["-", left, right]` | Subtract the right expression from the left |
| `["*", left, right]` | Multiply two expressions |
| `["if", test, a, b, c, yes, no]` | Compare a·x² + b·x + c with zero and choose one of the two expressions |

Use `<`, `<=`, `==`, `!=`, `>=` or `>` as the comparison string. Each coefficient has magnitude at most 10³⁰. For large values use tools that preserve arbitrary precision integers. Rounding JSON numbers through floating point can change the answer.

Input is limited to 65,536 bytes, 95 expression nodes and depth 24 counting the root as one. A conditional counts as one node plus its two expressions. Coefficients are separate from its children. The maximum polynomial degree is eight. The index has degree one. Constants have degree zero. Products add degrees, and the remaining operations take the larger degree of their two children. Every branch must be valid even if the requested length is zero. Use trusted local files. Invalid inputs produce a diagnostic on standard error and exit status two.

## Rebuild without a network connection

The release uses Go 1.27.5 and the standard library. The source uses features available in Go 1.23 or later. From the extracted directory run

```sh
cd source
GOTOOLCHAIN=local GOPROXY=off go test ./...
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -trimpath -buildvcs=false -ldflags="-s -w" -o ../rebuilt ./cmd/curve
cd ..
./rebuilt examples/orders.json
```

The [full study](https://github.com/hugolikesC/speedups/tree/main/benchmarks/accelerator/first-command/fast-curve) includes the original solver, measurements and verification instructions. In the [launch tests](https://github.com/hugolikesC/speedups/blob/main/benchmarks/accelerator/first-command/fast-curve/RESULTS.md) individual commands were about as fast as in 1.0. The large time saving came from sending several requests together. To avoid process startup in a Go application, use `curve.Sum` from the matching source.
