# Replay the complete command comparison

Use a trusted checkout of this repository. Run the commands below inside this study directory with a local Go toolchain, CPython 3.13 and CPython 3.15. The Python subprocess comparisons expect a separate environment for each interpreter with the portable [0.25.0 release](https://github.com/hugolikesC/speedups/releases/tag/v0.25.0) installed. Supply the absolute paths to those interpreters in `PY313` and `PY315`.

## Verify the stored results

```sh
python3.13 -IBS -bb audit.py verify --inputs
python3.15 -IBS -bb audit.py verify
```

The first command re-creates the input signatures, independent answers and recorded order. Both reconstruct the tables and check the selection. To check the built program as well, build the source and run the examples.

```sh
out=$(mktemp -d)
export CGO_ENABLED=0 GOWORK=off GOPROXY=off GOTOOLCHAIN=local
export GOFLAGS="-buildvcs=false"
go test -count=1 ./...
go vet ./...
python3.13 -IBS -bb choose.py
go build -trimpath -o "$out/trial" ./cmd/trial
go build -trimpath -ldflags="-s -w" -o "$out/chosen" ./cmd/step
go build -trimpath -ldflags="-s -w" -o "$out/compare" ./cmd/compare
python3.13 -IBS -bb examples.py "$out/chosen"
```

## Collect a fresh comparison

The commands below keep the published selection fixed, even if another solver wins on your machine. They do not overwrite existing measurements. The control program contains workload-specific functions and only supports its assigned generated inputs.

```sh
python3.13 -IBS -bb screen.py "$out/development.jsonl" --measure "$out/trial" --inputs
python3.13 -IBS -bb launch.py 1 "$PY313" "$out/chosen" "$out/compare" "$out/one.jsonl"
python3.15 -IBS -bb launch.py 2 "$PY315" "$out/chosen" "$out/compare" "$out/two.jsonl"
```

Use the original measured trial executable with [the probe script](declines.py) for a byte-identical verification. The script checks the build hash in the development file. This check is deliberately sensitive to toolchain changes. On a fresh machine the build instructions still allow separate timing and testing. Rebuilding [the release archive](package.py) with `python3.13 -IBS -bb package.py "$out/chosen" "$out/archive"` requires the same release binary hash. It checks input files, embedded sources, examples and archive reproducibility.
