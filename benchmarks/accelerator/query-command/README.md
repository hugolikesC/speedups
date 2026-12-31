# Speedups Sum

Compute one integer sum over one to eight related tables. The command reads a limited comprehension as **data**. It accepts no callbacks, runs no supplied code and keeps no index after exit. It builds lookups for the current rows, reduces matching choices and emits a signed decimal integer followed by a newline.

The [development comparison](SCREEN.md) selected [AM](engines/AM/README.md) from 24 candidates. It performs bounded machine arithmetic where safe and uses arbitrary precision for large values. Trying a separate checked solver first missed the required saving. The [original pilot](https://github.com/hugolikesC/speedups/tree/ed4dcd44545105d10f889e67e4fb899034218024/benchmarks/accelerator/query-command) paired BT with AN before ranking. The existing [Python interface](../../../docs/sums.md) also supports grouped outputs.

[Download 1.0.0](https://github.com/hugolikesC/speedups/releases/tag/sum-v1.0.0) · [Short report](SUMMARY.md) · [Distribution guide](RELEASE.md) · [4,280 fresh commands](RESULTS.md) · [Reproduction](REPLAY.md)

On one Apple Silicon Mac the command finished sooner than the installed Python solver on all 72 reserved jobs in two passes. The ratios of totals were 4.69× and 3.90×. The other general Go implementation beat the selection on the second pass in total. This measures process and runtime costs alongside the numerical work.

## Try one calculation

Start in this directory with a local Go toolchain, version 1.23 or later. The command has no external module dependencies. From a trusted checkout on macOS or Linux, run

```sh
out=$(mktemp -d)
GOTOOLCHAIN=local GOPROXY=off CGO_ENABLED=0 go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$out/speedups-sum" ./cmd/query
printf '%s\n' '{"orders":[[2,7,0,6],[3,8,0,9]],"offers":[[1,6,100,0],[2,10,150,0]]}' > "$out/tables.json"
"$out/speedups-sum" 'sum(o[0]*q[2] for o in orders for q in offers if q[1]>=o[3])' "$out/tables.json"
```

The answer is **950**. The first order can use both offers at prices 100 and 150, giving twice their sum. The second can use only the offer at 150, giving another 450. To pipe the JSON through standard input, replace the file path with a single hyphen. Quote the expression so that the shell passes it intact.

## Contract

* The [formula](schema/parse.go) has at most 1,024 ASCII bytes. Use spaces for whitespace. Write `sum(expression for x in A for y in B if x[1] < y[2])` with one to eight loops and a single expression. Row and table names must be distinct. Start each with a letter and continue with letters, digits or underscores. Avoid Python keywords and the word `sum`.
* The first loop has no condition. Each subsequent loop can compare a field in the current row with one field in any earlier row, in either order. Comparisons are `==`, `!=`, `<`, `<=`, `>` and `>=`. Leave the comparison out to choose independently. Each physical row counts. Duplicate values preserve multiplicity.
* In the expression, use fields like `x[2]`, decimal integer literals, binary addition, subtraction and multiplication, and parentheses. A unary minus can precede a literal. Decimal numbers have no leading zeros except zero itself. The reader limits parser nesting to 64, expression height to 32 and expression tree size to 95 nodes. Full distribution may have at most 64 terms before combining duplicates. The bounds concern expressions and row fields. The result may exceed a machine integer.
* The [JSON input](schema/read.go) must be one object with the named arrays exactly once each. Any order is fine. Limit the file to 8 MiB. A table contains zero to 16,384 rows. Each row is an array of exactly four plain integers. Both fields and formula literals are between −1,000,000 and 1,000,000 inclusive. No floating point, nulls or exponents.
* A missing or repeated table, unknown field, excess key, unsupported operation or malformed row is an error. The program writes errors to standard error and exits with a nonzero status. An empty table in an otherwise valid calculation gives zero. Do not pass confidential data in command arguments. Treat the JSON file and build as local inputs.

## Check the build

```sh
GOTOOLCHAIN=local GOPROXY=off CGO_ENABLED=0 go test ./...
python3 -IBS -bb check.py "$out/speedups-sum"
python3 -IBS -bb check.py "$out/speedups-sum" --history
```

The [command check](check.py) starts a new process for each of 612 problems. The first 192 come from the [small query checks](../sum-query/challenges). The other 420 mix signed extremes, different comparisons, empty tables, cancellation and wide intermediate products. The expected answer uses an independent Python implementation. The optional historical test also exercises 124 familiar inputs, including the [repository metadata](../sum-query/DOCUMENTS.md). It needs that pinned Git history locally. The [generator](cases.py) saves no user data.

On one Apple Silicon Mac the pilot returned the expected bytes on both passes through these checks with Go 1.27.5. The checks establish agreement on those examples. They cannot guarantee correct behavior or faster execution for every possible query.
