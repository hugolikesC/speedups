# Eight operations in a single program

[Packet 1.2.0](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.2.0) · [Commands and examples](RELEASE.md) · [Measurements](RESULTS.md) · [Short report](SUMMARY.md) · [Repeat on earlier operations](repeat/RESULTS.md) · [Protocol](PLAN.md) · [Source](../cmd/expanded)

Packet 1.2 adds [grid totals](../../../../docs/grid.md) and [paired schedules](../../../../docs/paired.md) to the [previous six commands](../combined/README.md). The methods share a [fourth-degree calculation](../../lattice-sums/quartic/native/RESULTS.md). The [arithmetic comparison](../boundaries/RESULTS.md) selected one method per operation before the launch tests. The earlier command remains available for comparison.

## Reproduce the evidence

In a trusted checkout, run `python3 -IBS -bb audit.py verify` from this directory to check the saved results. It regenerates the requests, expected answers and order of the trials and recomputes the tables from raw observations. It does not rerun timings.

The following setup builds the measured command and a [small control](lean/main.go) with one request per launch. Both use the same typed Go arithmetic and JSON validation. The smaller program takes a bare numeric array and a command-line argument. The new command also has to handle the packet envelope and preserve output order. Go 1.27.5 on Apple Silicon was used for the recorded binaries.

```sh
work=$(mktemp -d)
export GOTOOLCHAIN=local GOWORK=off GOPROXY=off CGO_ENABLED=0
(
    cd ..
    go test ./cmd/expanded ./expanded/lean ./region ./edge
    go vet ./cmd/expanded ./expanded/lean ./region ./edge
    go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$work/packet" ./cmd/expanded
    go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$work/lean" ./expanded/lean
)
python3 -IBS -bb examples.py "$work/packet"
python3 -IBS -bb launch.py grid "$work/packet"
python3 -IBS -bb launch.py paired "$work/packet"
```

These checks compare every response with its expected value across 2,452 grids and 14,148 pairs of schedules. Tests include file and pipe inputs, early and late failures and a full packet.

For new measurements set `PACKET11` to the original [1.1.0 executable](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.1.0). Set `PY313` and `PY315` to your Python 3.13 and 3.15 interpreters. The runner pins the original command by digest. Each destination must be new.

```sh
for turn in 1 2
do
    if [ "$turn" = 1 ]; then py="$PY313"; else py="$PY315"; fi
    for kind in grid paired legacy
    do
        "$py" -IBS -bb launch.py "$kind" "$work/packet" --lean "$work/lean" \
            --original "$PACKET11" --turn "$turn" --dest "$work/$kind-$turn.jsonl"
    done
done
```

The driver uses the original [grid](../../grid-totals/interface/time_call.py), [paired](../../lattice-sums/interface/time_call.py) and [six-operation](../combined/measure.py) generators. The launch protocol uses the standard control code from those studies. There are three shuffled launches for each method per job in each setting. The second pass reverses the order within each group. The recordings exclude any incomplete runs.

The download includes the measured program and its build sources. The benchmark inputs, raw data and comparison program are in this checkout. To reproduce the archive, run `python3 -IBS -bb package.py "$work/packet" "$work/release" /path/to/Go-LICENSE` with the exact measured binary and the matching license.
