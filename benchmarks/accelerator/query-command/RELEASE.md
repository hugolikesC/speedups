# Speedups Sum 1.0.0

Calculate an exact integer total across multiple tables with one command. The program can combine rows with comparisons, including strict inequalities and unequal keys. It has no service, separate index, first-use training or online dependency.

## Try it

The executable in this archive is for Apple Silicon on macOS 13 or newer. It has an ad hoc signature and no Apple notarization. Check the download with `shasum -a 256 -c SHA256SUMS` before extracting it. From the extracted directory, verify the included files and try two examples.

```sh
shasum -a 256 -c CHECKSUMS.txt
./speedups-sum "$(cat examples/price.txt)" examples/price.json
./speedups-sum "$(cat examples/independent.txt)" examples/independent.json
```

The first result is 950. The second is 2,378,170,368 printed without separators. The second file contains only 384 rows, but a direct nested loop would visit 84,934,656 tuples. The command can aggregate those four tables separately.

For standard input use a single hyphen as the filename.

```sh
printf '%s\n' '{"sales":[[3,8,0,0],[5,7,0,0]]}' | ./speedups-sum 'sum(s[0]*s[1] for s in sales)' -
```

The expected output is 59. Each successful command writes one signed decimal integer followed by a newline. On failure it exits with nonzero status and a diagnostic on standard error. The optional `python3 -IBS -bb examples.py ./speedups-sum` runs six exact examples plus rejection checks from trusted local files.

## Inputs

Write a single `sum` over one to eight loops. Use a distinct table name and row variable in each loop. Names start with a letter and continue with ASCII letters, digits or underscores. Supply a JSON object with exactly those tables, each an array of up to 16,384 rows. Every row is an array of four plain integers with magnitudes up to a million. Use at most 8 MiB. Row multiplicity matters. If any table is empty, a valid query returns zero.

Read a field with a literal index from zero to three. Use decimal integers of magnitude at most a million, parentheses and binary addition, subtraction and multiplication. A negative literal is allowed. A loop after the first may include one comparison between a field on its row and a field from an earlier row. Use `==`, `!=`, `<`, `<=`, `>` or `>=`. The maximum input expression length is 1,024 ASCII bytes with ordinary spaces. The engine also limits nesting, tree size and term expansion. It reads the expression as data and never executes it. Use local, trusted inputs. Avoid confidential data in command arguments.

## Build from source

The included source tree contains the selected calculation, command, reader and tests. It uses only the Go standard library. From the extracted directory, with a local Go 1.23 or newer toolchain, run

```sh
cd source
export GOTOOLCHAIN=local GOWORK=off GOPROXY=off CGO_ENABLED=0
go test ./...
go vet ./...
go build -trimpath -buildvcs=false -ldflags="-s -w" -o ../rebuilt ./cmd/query
cd ..
python3 -IBS -bb examples.py ./rebuilt
```

The release build used Go 1.27.5 on one Apple Silicon Mac. Only that platform was tested. The [selection and tradeoffs](https://github.com/hugolikesC/speedups/blob/cab5ed8283f6fefed25cc6e68708c16283865d56/benchmarks/accelerator/query-command/SCREEN.md) describe first calls on prepared rows with parsed formulas. Command startup, parsing, validating inputs and producing output have additional costs. Different workloads can favor different methods.
