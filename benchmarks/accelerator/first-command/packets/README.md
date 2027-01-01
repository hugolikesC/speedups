# Speedups Packet

[Guide](RELEASE.md) · [Results](RESULTS.md) · [Short report](SUMMARY.md) · [Design](DESIGN.md) · [Raw data](measurements)

See [Packet 1.1](../combined/README.md) for a combined command with two more operations. This directory preserves Packet 1.0 and its four-operation measurements.

One launch reads one to 128 ready requests and emits the exact answers in order. It shares the same four calculations as [Speedups First](../README.md). The shortcut is useful when starting a fresh process per calculation takes much longer than the calculations themselves.

The [release download](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.0.0) includes example files, a binary for Apple Silicon and source for rebuilding offline. The [follow-up comparison](VARIANTS.md) removes process launch and input conversion and tests a second set of Python implementations on the same applications. The [reader comparison](../readers/README.md) measures a separate part of first-use cost.

## Try it in this checkout

From the directory containing this file with Go 1.23 or newer, build and exercise the program offline. For users of the prebuilt archive, the [release guide](RELEASE.md) explains the examples and format.

```sh
export GOTOOLCHAIN=local GOWORK=off GOPROXY=off CGO_ENABLED=0
go test ../cmd/packet
go vet ../cmd/packet
go build -trimpath -buildvcs=false -ldflags="-s -w" -o ./speedups-packet ../cmd/packet
python3 -IBS -bb examples.py ./speedups-packet
python3 -IBS -bb stress.py ./speedups-packet
```

The last command checks 192 additional batches, including 96 expected rejections. The program buffers successful answers until the final request is checked.

## Verify the comparison

In a trusted checkout the first command rechecks the ordering, measurements, totals and report. The second command also generates all the inputs and checks the complete responses against the application controls and an independent calculation.

```sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb audit.py verify --inputs
python3 -IBS -bb variants.py verify --inputs
python3 -IBS -bb measure.py ./speedups-packet
```

The archived measurement controller checks the measured binaries by digest. To repeat with the original [single-command binary](https://github.com/hugolikesC/speedups/releases/tag/first-v1.0.0) and the packet binary, install the portable [0.27.0 wheel](https://github.com/hugolikesC/speedups/releases/tag/v0.27.0) in fresh CPython 3.13 and 3.15 environments. Point FIRST at the original individual executable and PY313 and PY315 at the corresponding Python executables. Use new output files. To test a local build with a different digest, run the example and stress commands directly.

```sh
python3.13 -IBS -bb measure.py ./speedups-packet --turn 1 --python "$PY313" --first "$FIRST" --dest local-1.jsonl
python3.15 -IBS -bb measure.py ./speedups-packet --turn 2 --python "$PY315" --first "$FIRST" --dest local-2.jsonl
```
