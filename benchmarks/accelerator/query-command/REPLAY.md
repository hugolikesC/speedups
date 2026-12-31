# Rebuild and replay the command comparison

The [source decision](https://github.com/hugolikesC/speedups/blob/cab5ed8283f6fefed25cc6e68708c16283865d56/benchmarks/accelerator/query-command/SCREEN.md) and [generator fingerprint](RESERVED.txt) were published before the reserved set was opened. The [timing definition](DESIGN.md) explains what each method does. These commands assume a trusted checkout and an ordinary Go toolchain. Use an empty directory for new data. The full input reconstruction needs the earlier [documentation snapshot](../sum-query/DOCUMENTS.md) in local Git history.

## Verify the published evidence

The first command reads only the checkout. The second reconstructs parameter rows, text and expected answers, including the historical corpus. Neither repeats the timings. The remaining commands verify the generated registry, compiled source choice and package tests.

```sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb audit.py verify --inputs
export GOTOOLCHAIN=local GOWORK=off GOPROXY=off CGO_ENABLED=0
python3 -IBS -bb registry.py
python3 -IBS -bb choose.py
go test -count=1 ./...
go vet ./...
```

## Make fresh observations

Set PY313 and PY315 to the Python executables in separate environments containing the [0.24.0 pure wheel](https://github.com/hugolikesC/speedups/releases/download/v0.24.0/speedups_lab-0.24.0-py3-none-any.whl). Set the Go environment as above. The repeated screen may give a different ranking. The following command comparison uses the published selection regardless of your local ranking.

```sh
out=$(mktemp -d)
go build -trimpath -buildvcs=false -o "$out/trial" ./cmd/trial
python3.13 -IBS -bb screen.py "$out/development.jsonl" --measure "$out/trial"
go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$out/speedups-sum" ./cmd/query
go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$out/compare" ./cmd/compare
python3.13 -IBS -bb check.py "$out/speedups-sum" --history
python3.13 -IBS -bb launch.py 1 "$PY313" "$out/speedups-sum" "$out/compare" "$out/first.jsonl"
python3.15 -IBS -bb launch.py 2 "$PY315" "$out/speedups-sum" "$out/compare" "$out/second.jsonl"
```

The original [decline measurement](declines.py) checks the digest of the exact trial executable used during selection. The [archive builder](package.py) likewise accepts only the measured release executable. Building a different Go version, OS or architecture can change the bytes. The [offline example checks](examples.py) work on a new local build without requiring the original fingerprints.

```sh
python3 -IBS -bb examples.py "$out/speedups-sum"
```
