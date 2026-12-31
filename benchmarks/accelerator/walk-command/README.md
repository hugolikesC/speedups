# Weighted routes from a file

[Results](RESULTS.md) · [Plan](DESIGN.md) · [Selection](SCREEN.md) · [Python version](../workflow-steps/README.md) · [Combined command](../first-command/DESIGN.md)

Give each state a fixed successor and an integer departure cost. For each pair of starting state and step count the result contains the final state and the exact sum of those costs. States start at zero. Zero steps leave the starting state and add nothing. Query order and duplicates are preserved.

## Try a route

From this directory with Go 1.23 or later, build without external packages.

```sh
export GOTOOLCHAIN=local GOWORK=off GOPROXY=off CGO_ENABLED=0
go test ./...
go vet ./...
go build -trimpath -buildvcs=false -ldflags="-s -w" -o ./speedups-walk ./cmd/walk
printf '%s\n' '[[1,2,1],[7,-2,5],[[0,0],[0,7],[2,1000000000000000]]]' | ./speedups-walk -
```

The answer is `[[0,0],[1,16],[2,1500000000000000]]`. From state zero the first step costs seven. Three more trips around the two-state loop add three each. The long request makes half a quadrillion laps.

Use the path to a JSON file in place of the hyphen. Limit input to 16 MiB, with 1 to 200,000 states, as many signed departure costs of magnitude up to one million and up to 200,000 queries of zero to 10¹⁵ steps each. Use integer literals without exponents. Some answers exceed 64 bits. Choose an output reader that preserves large integers.

## Check the study

Run the following from this directory in a trusted checkout with Python 3.13 or newer. The optional input check regenerates the workloads and independently computes expected outputs. Neither mode needs a timer.

```sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb audit.py verify --inputs
```

To repeat the timings, build the command above and build `./cmd/compare` and `./cmd/trial` with the same flags. The comparison binary has the second general solver and 24 application specialists. Install the portable [0.27.0 wheel](https://github.com/hugolikesC/speedups/releases/tag/v0.27.0) in clean CPython 3.13 and 3.15 environments. Set the variables below to the paths of their Python executables and to the three native programs. Choose new paths for the output files. Results depend on the interpreter, hardware, cache state and system load.

```sh
python3 -IBS -bb screen.py development-local.jsonl --measure "$TRIAL" --inputs
python3 -IBS -bb probes.py "$TRIAL" probes-local.jsonl
python3 -IBS -bb launch.py 1 "$PY313" "$WALK" "$COMPARE" commands-local-1.jsonl
python3 -IBS -bb launch.py 2 "$PY315" "$WALK" "$COMPARE" commands-local-2.jsonl
```

The archived probe script checks the digest of the original trial build. To test a different build use the development checks in [screen.py](screen.py) and keep the resulting records distinct. The launch scripts verify answers for every executable invocation.
