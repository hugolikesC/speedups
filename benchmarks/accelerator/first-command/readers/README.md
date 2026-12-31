# Reading one table or schedule

[All results](RESULTS.md) · [Harness](../cmd/readers/main.go) · [Audit](audit.py) · [Document generator](cases.py)

The fastest first-pass schedule reader was [AY](step/AY/README.md). On 48 valid schedules the original reader took 7.947 and 8.199 times as long in total. The fastest first-pass table reader was [D](sum/D/README.md). The original took 2.438 and 2.489 times as long on 48 valid table documents. Each won every valid input in both passes on this collection. The command readers include copying from a stream. The experimental readers consume an existing slice. The programs distributed as Speedups First and Speedups Packet retain their measured implementations.

## Replay

Use a trusted checkout. Run from this directory with CPython 3.13 or newer and a local Go 1.23 or newer toolchain. The last two commands collect new local data. Measured on Apple Silicon with Go 1.27.5, the benchmark executable had SHA-256 `fc244cc04e518eaf5f5b12fb5d0a31e84baa9da713d15cdd0a8789cc2a008b44`.

```sh
python3 -IBS -bb audit.py verify --inputs
export GOPROXY=off CGO_ENABLED=0 GOWORK=off GOTOOLCHAIN=local
go test -count=1 ./...
go vet ./... ../cmd/readers
go build -trimpath -buildvcs=false -ldflags="-s -w" -o ./trial ../cmd/readers
python3 -IBS -bb cases.py > local.in
./trial 1 < local.in > local-1.jsonl
./trial 2 < local.in > local-2.jsonl
```

The table fixtures require both red and blue in any order. Valid inputs include escaped names, empty tables, signed values and boundary lengths. The schedule fixtures range from single fields to dense update matrices. Invalid examples are correctness controls. They do not count toward the timing comparisons. The limits and accepted inputs are specific to these two schemas.
