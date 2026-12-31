# Speedups First

[Download 1.0.0](https://github.com/hugolikesC/speedups/releases/tag/first-v1.0.0) · [User guide](RELEASE.md) · [Results](RESULTS.md) · [Specialist controls](EXPERTS.md) · [Plan](DESIGN.md) · [Audit](audit.py)

Use one executable for a sum across linked tables, a sum over nested integer ranges, a repeating schedule of updates or a path through a deterministic system. It performs one calculation per process. Each command uses an explicit verb. It saves no state between launches.

```sh
export GOTOOLCHAIN=local GOWORK=off GOPROXY=off CGO_ENABLED=0
go test ./...
go vet ./...
go build -trimpath -buildvcs=false -ldflags="-s -w" -o speedups-first ./cmd/first
python3 -IBS -bb examples.py ./speedups-first
printf '%s\n' '{"n":4}' | ./speedups-first ranges 'sum(i+j for i in range(n) for j in range(i+1))' -
```

The example prints `30`. Build inside this directory in a trusted checkout with Go 1.23 or later. There are no external modules. The [archive builder](package.py) includes all five local modules with their selected source and tests. Download the prebuilt Apple Silicon release from the [release list](https://github.com/hugolikesC/speedups/releases).

For several requests ready at once, see [Speedups Packet](packets/README.md) and [the comparison with separate launches](packets/RESULTS.md).

## What combining costs

The four original executables were 2,714,386, 2,029,154, 2,697,522 and 1,773,954 bytes. The combined one is 2,831,394 bytes, a 69.3% saving compared with installing all four. If you only use one command, its standalone binary is smaller. The combined executable took 0.6% and 2.4% longer in total than launching the matching standalone commands on 72 reserved problems. Individual differences were larger in both directions.

The [two passes](RESULTS.md) cover 2,880 launches. The comparison with fresh Python processes includes interpreter and library startup. No training jobs or indexes are required. The kernels use different mathematical properties and cannot accelerate arbitrary programs.

## Audit or repeat

Run from this directory. The second command also recreates the data and checks all 72 answers by literal calculation. It needs the benchmark sources in the checkout.

```sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb audit.py verify --inputs
python3 -IBS -bb experts.py verify
```

To retime the experiment, install the portable [0.27.0 Python wheel](https://github.com/hugolikesC/speedups/releases/tag/v0.27.0) in two clean environments. Set PY313 and PY315 to the paths of the respective interpreters. Build the [sum](../query-command/README.md), [ranges](../range-command/README.md), [step](../step-command/README.md) and [walk](../walk-command/README.md) commands with the same options, then point SUM, RANGES, STEP and WALK at those executables. The controller takes the combined command first, then the four separate ones in this order. Each output path must be new.

```sh
python3 -IBS -bb launch.py 1 "$PY313" ./speedups-first "$SUM" "$RANGES" "$STEP" "$WALK" local-1.jsonl
python3 -IBS -bb launch.py 2 "$PY315" ./speedups-first "$SUM" "$RANGES" "$STEP" "$WALK" local-2.jsonl
```

For the [follow-up comparison](EXPERTS.md), 24 tailored Python solutions each run against the combined program on their own application. The two passes use the same input records as the original comparison. The application-specific solver receives the parameters without parsing source code.

```sh
python3 -IBS -bb experts.py measure --turn 1 --python "$PY313" --program ./speedups-first --dest paired-1.jsonl
python3 -IBS -bb experts.py measure --turn 2 --python "$PY315" --program ./speedups-first --dest paired-2.jsonl
```

The archival audit checks the measured executable identities. New builds can have different hashes. Preserve new records separately. The script checks every output before accepting its time.
