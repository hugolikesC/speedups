# Speedups Ranges 1.0.0

Total the contribution of many positions in a nested loop. Each loop may depend on earlier indices. The solver eliminates one index at a time and computes the exact integer sum of each polynomial. It reads the question as data, never executes supplied source and keeps no saved plan.

## Try it

The executable in this archive is for Apple Silicon on macOS 13 or newer. It has an ad hoc signature and no Apple notarization. Check the download with `shasum -a 256 -c SHA256SUMS` before extracting it. From the extracted directory, verify the included files and try two examples.

```sh
shasum -a 256 -c CHECKSUMS.txt
./speedups-ranges "$(cat examples/stair.txt)" examples/stair.json
./speedups-ranges "$(cat examples/windows.txt)" examples/windows.json
```

The first example totals a triangular collection of lengths. Row i has lengths i+1 down to one and each unit costs three. The four rows cost 3, 9, 18 and 30, giving 60. The second counts every contiguous window in a trillion blocks. It prints `500000000000500000000000`.

The hyphen reads parameters from standard input.

```sh
printf '%s\n' '{"n":4,"c":3}' | ./speedups-ranges 'sum((i-j+1)*c for i in range(n) for j in range(i+1))' -
```

## Expressions

Supply one line, up to 1,024 ASCII bytes with ordinary spaces. Use a single `sum` over one to five `for` clauses. Write each clause as `for name in range(stop)`. The indices start at zero, advance by one, and exclude the stop. Use distinct ASCII names starting with a letter, continuing with letters, digits or underscores. Avoid reserved words and names already used for parameters.

A stop can add a nonnegative constant offset and nonnegative integer multiples of earlier indices, for example `n+2*i+j`. Put the multiplier first. Each index coefficient is at most eight and the constant term is at most 10¹⁵. The summand permits addition, subtraction, multiplication, parentheses and signed integer literals. Constants there must have magnitude at most a million. Its degree plus the number of loops cannot exceed ten. Expression limits also apply to depth and node count. No arbitrary code, lookup, division, comparisons or calls.

The second argument names a JSON file containing all and only the named parameters, up to 64 entries and 64 KiB. Use plain integer decimal notation, with no separators, fractional parts or exponents. Use trusted local data. Avoid confidential arguments on command lines. Success prints one signed integer with a trailing newline. Errors give a diagnostic and a nonzero exit status.

## Build from source

The included source tree contains the selected calculation, command, reader and tests. It uses only the Go standard library. From the extracted directory, with a local Go 1.23 or newer toolchain, run

```sh
cd source
export GOTOOLCHAIN=local GOWORK=off GOPROXY=off CGO_ENABLED=0
go test ./...
go vet ./...
go build -trimpath -buildvcs=false -ldflags="-s -w" -o ../rebuilt ./cmd/ranges
cd ..
python3 -IBS -bb examples.py ./rebuilt
```

The release build used Go 1.27.5 on one Apple Silicon Mac. Only that platform was tested. The [selection](https://github.com/hugolikesC/speedups/blob/767fd353675c09bbcb4984caf8f7669f7809b80f/benchmarks/accelerator/range-command/SCREEN.md) timed calculation after reading. The [study design](https://github.com/hugolikesC/speedups/blob/767fd353675c09bbcb4984caf8f7669f7809b80f/benchmarks/accelerator/range-command/DESIGN.md) separates that ranking from whole commands. Performance depends on the job and runtime.
