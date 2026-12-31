# Speedups Step 1.0.0

Advance a repeating schedule of integer updates. A command reads one small file, computes the final state and exits. The shortcut composes a full period of updates, reuses powers within this calculation and handles leftover steps in order. It discards the plan at exit.

## Try it

The executable in this archive is for Apple Silicon on macOS 13 or newer. It has an ad hoc signature and no Apple notarization. Check the download with `shasum -a 256 -c SHA256SUMS` before extracting it. From the extracted directory, verify the included files and try two examples.

```sh
shasum -a 256 -c CHECKSUMS.txt
./speedups-step examples/shifts.json
./speedups-step examples/inventory.json
```

The first command starts with stock ten and a running total of zero. One shift receives three, and the next dispatches one. Each adds the closing stock to the running total. Three shifts finish at `[15,40]` because 13 + 12 + 15 is 40. The second example uses the same two shifts for two trillion individual updates. Its result is `[2000000000010,2000000000023000000000000]`.

The hyphen reads one document from standard input.

```sh
printf '%s\n' '[[10,0],[[[1,0,3],[1,1,3]],[[1,0,-1],[1,1,-1]]],3]' | ./speedups-step -
```

## File format

Use a JSON array of three elements. The first is an array of 1 through 16 integers for the starting fields. The second is a schedule of 1 through 16 steps. Each step has one row per output field. Give one coefficient for every input field followed by a constant offset. All rows in a step use the old fields simultaneously. Starting fields, coefficients and offsets have magnitude at most a million. The third element counts **individual steps**, from zero through 10¹⁵. The first step starts the next period after the last step.

In the example, the first row adds three to the stock. The second adds the old stock plus three to the accumulated amount. A row cannot refer to another new field. Include that field’s formula directly when needed.

Keep files within 128 KiB. Use integers in decimal notation, no fractions, exponents or nulls. Use trusted local data. Output is a compact JSON array of exact integers followed by a newline. Some results exceed the precision of floating-point JSON readers. Use a reader that supports large integers. The calculation limits its matrices and results to 4,096 bits. A job can exceed the budget even if later updates would cancel the large intermediate. Errors give a diagnostic and nonzero exit status.

## Build from source

The included source tree contains the selected calculation, command, reader and tests. It uses only the Go standard library. From the extracted directory, with a local Go 1.23 or newer toolchain, run

```sh
cd source
export GOTOOLCHAIN=local GOWORK=off GOPROXY=off CGO_ENABLED=0
go test ./...
go vet ./...
go build -trimpath -buildvcs=false -ldflags="-s -w" -o ../rebuilt ./cmd/step
cd ..
python3 -IBS -bb examples.py ./rebuilt
```

The release build used Go 1.27.5 on one Apple Silicon Mac. Only that platform was tested. The [selection](https://github.com/hugolikesC/speedups/blob/8e75931c36354dfdc77e723030090cd04a0f1794/benchmarks/accelerator/step-command/SCREEN.md) timed calculation after reading. The [whole process comparison](https://github.com/hugolikesC/speedups/blob/29d329a5f24092e7357c3e8f1a053a9bba1d437b/benchmarks/accelerator/step-command/RESULTS.md) includes launch and input. Performance depends on the job and runtime.
