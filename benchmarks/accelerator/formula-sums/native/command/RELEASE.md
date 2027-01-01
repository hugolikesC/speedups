# Speedups Packet 1.3.0

Use one launch for several independent calculations. Send up to 128 different requests in a single file. Read one exact answer per line in the original order. The program uses no saved index, background worker or external service.

## Run the examples

The prebuilt program targets macOS 13 or newer on Apple Silicon. Its signature is ad hoc and it is not notarized by Apple. Verify the archive with `shasum -a 256 -c SHA256SUMS` before unpacking. In the extracted folder run

```sh
shasum -a 256 -c CHECKSUMS.txt
./speedups-packet examples/mixed.jsonl
./speedups-packet examples/formula.jsonl
./speedups-packet examples/wide.jsonl
./speedups-packet examples/full.jsonl | diff - examples/full.txt
```

The first file combines a sum across two tables, a triangular sum, stock updates, three routes, a conditional rate, a set of charges rounded to whole boxes, a grid of kits, two packing schedules and a formula for a changing tariff. The answers are

```text
56
30
[15,40]
[[0,0],[1,16],[2,1500000000000000]]
140
188
126
500000000000000
16
```

The second file demonstrates all four formula shapes. The third gives some results too large for common floating-point readers. The last file checks ordering across a full set of 128 requests. It produces no diff on success. The optional `python3 -IBS -bb examples.py ./speedups-packet` also checks delivery through a pipe, with and without a final newline, plus rejection of invalid late requests. No Python installation is needed for the program itself.

## Write a formula directly

The new `formula` operation reads a short integer sum and an object of named values. The four examples below change a tariff, pay for whole boxes, count times one schedule leads another and add the weights of feasible kits.

~~~sh
./speedups-packet - <<'JOBS'
["formula","sum(x*x if x<cut else x+2 for x in range(n))",{"n":5,"cut":3}]
["formula","sum(((items+x+box-1)//box)*(price+rise*x) for x in range(n))",{"n":5,"items":9,"box":5,"price":10,"rise":2}]
["formula","sum(1 for x in range(n) if x//2 > (x-1)//2)",{"n":1000000000000000}]
["formula","sum(x*y for x in range(n) for y in range(h) if x+y<=limit)",{"n":8,"h":8,"limit":7}]
JOBS
~~~

Read the answers in order, one integer per line. The tariff contributes 0, 1, 4, 5 and 6. The second example needs 2, 2, 3, 3 and 3 boxes. The last two requests have the same meanings as the explicit `paired` and `grid` examples below.

~~~text
16
188
500000000000000
126
~~~

The text is a restricted arithmetic language. Packet does not run it as Python. An unsupported expression fails the batch. Use the exact range forms above and provide exactly the external names in the object.

- Use one ASCII line of 1 to 1,024 characters, at most 320 tokens and ordinary spaces. Use up to 64 different parameter names, each 1 to 64 characters, beginning with an ASCII letter and continuing with letters, digits or underscores. Python keywords, `sum`, `range`, `x` and `y` are reserved. Duplicate keys fail.
- Use plain integers of magnitude at most 10¹⁵. Dimensions must be nonnegative. Use decimal literals without extra leading zeros. No quoted numbers, booleans, floats or exponent notation. The parameter object may occupy at most 64 KiB.
- Charges allow integer addition, subtraction, multiplication, unary signs, parentheses and literal powers two and three. Total degree cannot exceed three, counting a rounded quantity as one variable. Intermediate coefficients must fit within ±10¹⁵ and final charge coefficients within ±10⁶. This is a tighter intermediate limit than the Python reader uses.
- A one-dimensional charge can depend on a single repeated quantity rounded down by `//`. Use a linear numerator and a positive integer literal or single parameter as denominator. Parenthesize each rounded count before multiplying.
- A single comparison can select between two charges or filter the positions. Either compare polynomials with a difference of degree at most two and use charges in x alone, or compare two rounded counts and use x and the left count in the charges. Use one of `<`, `<=`, `==`, `!=`, `>=` or `>`.
- For a grid, use both ranges and optionally a final filter made of linear comparisons joined with `and`. No floor division, alternative payment or `!=` on this route. An equality uses two of the 48 available constraints. Coefficients of x and y in each resulting constraint have magnitude at most 10¹⁵.

## Use your data

Each line contains a JSON array of three values. The first is the command as a string. The second is a formula string for sum, ranges and formula, or an empty string for step, walk, curve, rounded, grid and paired. The third is the JSON data itself. Use a hyphen for standard input.

```sh
./speedups-packet - <<'JOBS'
["ranges","sum(i for i in range(n))",{"n":6}]
["step","",[[4],[[[1,2]]],3]]
["walk","",[[1,0],[3,-1],[[0,4],[1,0]]]]
["curve","",[12,["if","<",0,1,-10,["*",2,"x"],25]]]
["rounded","",[5,1,13,5,[0,0,10,0,2,0,0,0,0,0]]]
["grid","",[8,8,[[1,1,7]],[0,0,0,0,1,0,0,0,0,0]]]
["paired","",[1000000000000000,[1,0,2],">",[1,-1,2],[1,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0]]]
JOBS
```

The results are `15`, `[10]`, `[[0,4],[1,0]]`, `140`, `188`, `126` and `500000000000000` in that order. Give one request per physical line. LF and CRLF are accepted. Do not include blank lines. The entire input and entire output are each limited to 32 MiB. Use trusted local files with plain decimal integers. The program buffers results until every calculation succeeds. A bad request produces a diagnostic with the line number and a nonzero exit code. As with any program, a failure in the output device can interrupt delivery.

| Command | Data | Main limits |
| --- | --- | --- |
| formula | Object of named integer parameters | One range or two independent ranges, 64 parameters, 64 KiB |
| sum | Object of named tables, each an array of four-integer rows | 1 to 8 tables, up to 16,384 rows each, 8 MiB |
| ranges | Object of named integer parameters | 1 to 5 loops, 64 parameters, 64 KiB |
| step | [initial state, schedule of affine updates, ticks] | 1 to 16 fields and steps, 10¹⁵ ticks, 128 KiB |
| walk | [successors, signed departure costs, requests] | 200,000 states and requests, 10¹⁵ ticks each, 16 MiB |
| curve | [length, conditional expression] | 10¹⁵ positions, 95 nodes, degree 8, 64 KiB |
| rounded | [n, a, b, d, [ten weights]] | 10¹⁵ positions, degree 3, 64 KiB |
| grid | [width, height, rules, weights] | Up to 10¹⁵ positions per axis, 48 limits and ten weights |
| paired | [n, left, comparison, right, yes, no] | Up to 10¹⁵ positions, two rounded lines and two lists of ten weights |

The [first four operations](https://github.com/hugolikesC/speedups/blob/49e4cae57fa4285a30fa3c539542f95a383452c1/benchmarks/accelerator/first-command/RELEASE.md) follow the original rules. The [curve operation](https://github.com/hugolikesC/speedups/blob/curve-v1.1.0/benchmarks/accelerator/first-command/fast-curve/RELEASE.md) sums polynomial rates with quadratic decisions. Its example gives twice the index for the first ten items and 25 for the last two.

For [rounded quantities](https://github.com/hugolikesC/speedups/blob/v0.29.0/docs/rounded.md), sum a polynomial over indices x from zero up to n, excluding n. Set y to the floor of (a·x + b) / d. In order, the ten weights multiply 1, x, y, x², xy, y², x³, x²y, xy² and y³. Each weight has magnitude at most 10⁶. Both a and b have magnitude at most 10¹⁵. Use d from 1 through 10¹⁵. Lengths can start at zero. In the example, boxes of five items cost 10, 12, 14, 16 and 18 per box on successive orders. Orders of 9 through 13 items need 2, 2, 3, 3 and 3 boxes. Their total is 188. All JSON number inputs must be plain integers.

## Count combinations on a grid

A grid request describes the integers from zero up to the width and height, excluding those endpoints. Use one `[u,v,w]` rule per condition of the form ux + vy ≤ w. All conditions must hold. Use an empty list to include every point. Width and height may be zero. The magnitudes of u and v may be as large as 10¹⁵, and that of w may be as large as 10³⁰. Order the ten integer weights as in the rounded calculation, each with magnitude at most 10⁶.

With eight choices in each direction and a maximum total of seven, 36 kits are possible. The example gives each kit a weight of xy, counting ways to pick one item of each type. Adding all the weights gives 126. Replace the weights with `[1,0,0,0,0,0,0,0,0,0]` to obtain 36.

## Compare two schedules

At position x, a line `[a,b,d]` means floor((ax + b) / d), including when the numerator is negative. Use the same limits for a, b and d as in the rounded command. Use positions zero through n − 1. Put the two lines on the two sides of the comparison. Choose one of `<`, `<=`, `==`, `!=`, `>=` or `>`. Both weight arrays must be present. Use the first when the comparison holds and the second otherwise. In both arrays, y is the left line’s value. Use the same ten weights and bounds as before.

The example compares floor(x / 2) with floor((x − 1) / 2). At every even x the left count is larger, including zero. Giving those positions weight one and the others weight zero returns half of 10¹⁵.

## When it helps

On 24 large planning questions the plain Python loops took 11.88× to 16.80× as long as Packet from launch through exit. The Python formula reader used an exact shortcut and took 3.46× to 4.55× as long. Compiled Go programs written for each question traded places with Packet. With data already loaded, tailored programs in both languages were faster than the general expression interface.

We checked the [earlier operations](https://github.com/hugolikesC/speedups/blob/packet-v1.3.0/benchmarks/accelerator/formula-sums/native/command/TABLES.md) over 3,840 launches. Total times fell by 3.8% to 5.2% in each group, with 55 individual losses in 384 comparisons. The [full study](https://github.com/hugolikesC/speedups/blob/packet-v1.3.0/benchmarks/accelerator/formula-sums/native/command/RESULTS.md) used one Apple Silicon Mac. File pages could remain in memory. Installation and waiting to collect jobs were excluded. If your program already does the calculation inside a running process, include the cost of launching a separate command when you compare.

## Build locally

Use Go 1.23 or later. All package sources and local module references are included. The release used Go 1.27.5. From the extracted directory run

```sh
export GOTOOLCHAIN=local GOWORK=off GOPROXY=off CGO_ENABLED=0
for module in source/*-command
do
    (cd "$module" && go test ./... && go vet ./...) || exit 1
done
(cd source/first-command && go build -trimpath -buildvcs=false -ldflags="-s -w" -o ../../rebuilt ./cmd/formula)
python3 -IBS -bb examples.py ./rebuilt
```
