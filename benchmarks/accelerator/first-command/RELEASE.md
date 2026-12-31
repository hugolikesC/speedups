# Speedups First 1.0.0

Run four kinds of integer computation from one program. Give it an input file or pipe one JSON document to standard input. It starts, calculates an answer and exits. No network access, service, saved plans or warm-up runs are required.

The included executable targets Apple Silicon on macOS 13 or newer. It is ad hoc signed and has no Apple notarization. Use trusted local files. Check the archive with `shasum -a 256 -c SHA256SUMS` before extracting. Inside the extracted folder run

```sh
shasum -a 256 -c CHECKSUMS.txt
./speedups-first --help
./speedups-first sum "$(cat examples/orders.txt)" examples/orders.json
./speedups-first ranges "$(cat examples/stair.txt)" examples/stair.json
./speedups-first step examples/shifts.json
./speedups-first walk examples/route.json
```

| Command | What it computes | Expected answer |
| --- | --- | --- |
| sum | Multiply quantities by matching prices and adjustments | `56` |
| ranges | Add i + j for 0 ≤ j ≤ i < 4 | `30` |
| step | Track closing stock and accumulated closing stock over three shifts | `[15,40]` |
| walk | Report the final state and cost of each of three paths | `[[0,0],[1,16],[2,1500000000000000]]` |

Use a hyphen for standard input. A trillion nested ranges can have a short exact answer.

```sh
printf '%s\n' '{"n":1000000000000}' | ./speedups-first ranges 'sum(1 for i in range(n) for j in range(i+1))' -
```

This prints `500000000000500000000000`. Running `python3 -IBS -bb examples.py ./speedups-first` checks eight examples using files and pipes, plus six invalid calls. Python is optional and used only to run the checks.

## Input guide

Supply integer literals in decimal, without exponents or decimal points. One successful call prints an integer or a compact JSON array with a final newline. Read large numbers with a tool that preserves arbitrary precision. Invalid input gives a diagnostic on standard error and a nonzero exit status. Arguments can be visible to other local processes. Keep private values out of formulas.

### sum

Provide a single sum comprehension and a JSON object of named tables. Use one to eight loops, each over a separate table with a unique row variable. Each table has at most 16,384 rows. Each row has exactly four integers of magnitude at most one million. Input limit is 8 MiB. Multiplicity matters. A valid query involving an empty table gives zero.

Use fields such as `a[0]`, integer literals of magnitude at most one million, parentheses and the binary operators +, - and *. Each loop after the first may compare one field with a field on an earlier row using ==, !=, <, <=, > or >=. The reader enforces limits on size, nesting and term expansion.

### ranges

Use one to five clauses of the form `for i in range(stop)`. Indices start at zero and exclude the stop. A stop may add a nonnegative constant and nonnegative multiples of earlier indices. Write the multiplier first. The largest multiplier is eight. The largest constant stop is 10¹⁵. A summand uses integer constants of magnitude at most a million, indices, parameters, parentheses, addition, subtraction and multiplication. Its degree plus the number of loops must be at most ten.

Provide only the named parameters in a JSON object of at most 64 entries and 64 KiB. For both sum commands, use a single line of at most 1,024 ASCII bytes with ordinary spaces. Use distinct names beginning with a letter, followed by letters, digits or underscores. Avoid reserved words. The program parses a restricted language without executing supplied code.

### step

Supply `[state,schedule,ticks]`. Start with 1 to 16 fields. Each of the 1 to 16 scheduled steps contains one row per output field. A row has one coefficient per input and a final offset. Every row uses the same old state. Starting fields, coefficients and offsets have magnitude at most one million. The schedule repeats. The requested number of individual steps can be zero to 10¹⁵ inclusive. Limit the document to 128 KiB. Intermediate matrices and results have a 4,096-bit budget. Even if large numbers cancel later, a job can exceed the budget.

### walk

Supply `[successors,costs,queries]`. For 1 to 200,000 states starting at zero, specify the next state and signed departure cost of each. Costs have magnitude at most one million. Each of at most 200,000 requests is a pair of starting state and step count from zero to 10¹⁵. A request returns a pair of final state and sum of departure costs. Stopping at a state incurs no additional cost. Order and duplicates are preserved. Limit the document to 16 MiB.

## Build offline

The selected source, local module references and tests are included. With Go 1.23 or newer installed, start in the extracted directory.

```sh
export GOTOOLCHAIN=local GOWORK=off GOPROXY=off CGO_ENABLED=0
for module in source/*-command
do
    (cd "$module" && go test ./... && go vet ./...) || exit 1
done
(cd source/first-command && go build -trimpath -buildvcs=false -ldflags="-s -w" -o ../../rebuilt ./cmd/first)
python3 -IBS -bb examples.py ./rebuilt
```

The release used Go 1.27.5 on one Apple Silicon Mac. Across 72 new jobs in each of two passes, the installed Python command took 4.288 and 3.849 times as long overall. The individual Go tools took 0.994 and 0.977 times as long. These comparisons include starting a process, reading prepared inputs and returning results. Builds, installation and input generation are separate. System caches may be warm. See the [test plan](https://github.com/hugolikesC/speedups/blob/aea041c09c0d3abf11fdb9161d3dee337a1f1c5e/benchmarks/accelerator/first-command/DESIGN.md) for scope.
