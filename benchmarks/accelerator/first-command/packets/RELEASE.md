# Speedups Packet 1.0.0

Use one launch for several independent calculations. Send up to 128 different requests in a single file. Read one exact answer per line in the original order. The program uses no saved index, background worker or external service.

## Run the examples

The prebuilt program targets macOS 13 or newer on Apple Silicon. Its signature is ad hoc and it is not notarized by Apple. Verify the archive with `shasum -a 256 -c SHA256SUMS` before unpacking. In the extracted folder run

```sh
shasum -a 256 -c CHECKSUMS.txt
./speedups-packet examples/mixed.jsonl
./speedups-packet examples/wide.jsonl
./speedups-packet examples/full.jsonl | diff - examples/full.txt
```

The first file combines an aggregate across two tables, a triangular sum, stock updates and three routes. The answers are

```text
56
30
[15,40]
[[0,0],[1,16],[2,1500000000000000]]
```

The second gives some results too large for common floating-point readers. The last file checks ordering across a full set of 128 requests. It produces no diff on success. The optional `python3 -IBS -bb examples.py ./speedups-packet` also checks delivery through a pipe, with and without a final newline, plus rejection of invalid late requests. No Python installation is needed for the program itself.

## Use your data

Each line contains a JSON array of three values. The first is the command as a string. The second is a formula string for sum and ranges, or an empty string for step and walk. The third is the JSON data itself. Use a hyphen for standard input.

```sh
./speedups-packet - <<'JOBS'
["ranges","sum(i for i in range(n))",{"n":6}]
["step","",[[4],[[[1,2]]],3]]
["walk","",[[1,0],[3,-1],[[0,4],[1,0]]]]
JOBS
```

The results are 15, [10] and [[0,4],[1,0]]. Give one request per physical line. LF and CRLF are accepted. Do not include blank lines. The entire input and entire output are each limited to 32 MiB. Use trusted local files with plain decimal integers. The program buffers results until every calculation succeeds. A bad request produces a diagnostic with the line number and a nonzero exit code. As with any program, a failure in the output device can interrupt delivery.

| Command | Data | Main limits |
| --- | --- | --- |
| sum | Object of named tables, each an array of four-integer rows | 1 to 8 tables, up to 16,384 rows each, 8 MiB |
| ranges | Object of named integer parameters | 1 to 5 loops, 64 parameters, 64 KiB |
| step | [initial state, schedule of affine updates, ticks] | 1 to 16 fields and steps, 10¹⁵ ticks, 128 KiB |
| walk | [successors, signed departure costs, requests] | 200,000 states and requests, 10¹⁵ ticks each, 16 MiB |

Read the [complete expression grammar and limits](https://github.com/hugolikesC/speedups/blob/49e4cae57fa4285a30fa3c539542f95a383452c1/benchmarks/accelerator/first-command/RELEASE.md). Each request uses the exact same calculations as Speedups First 1.0.0. There is no expression execution, shared mutable state or dependency between requests.

## When it helps

At 32 requests the same operations run one process at a time took 30.668 and 30.696 times as long overall. The batch averaged about 10 milliseconds across 24 application medians. The installed Python accelerator using one process for all 32 took 5.243 and 4.693 times as long. The [experiment](https://github.com/hugolikesC/speedups/blob/5a04fdbf59f208431b9bb2b10eddcce4d25325a3/benchmarks/accelerator/first-command/packets/DESIGN.md) used one Apple Silicon Mac and small calculations with all files ready. These figures include starting a process, reading, computing, capturing answers and exiting. They exclude waiting to fill a batch. For one urgent request, there is no reason to wait for another.

## Build locally

Use Go 1.23 or later. All package sources and local module references are included. The release used Go 1.27.5. From the extracted directory run

```sh
export GOTOOLCHAIN=local GOWORK=off GOPROXY=off CGO_ENABLED=0
for module in source/*-command
do
    (cd "$module" && go test ./... && go vet ./...) || exit 1
done
(cd source/first-command && go build -trimpath -buildvcs=false -ldflags="-s -w" -o ../../rebuilt ./cmd/packet)
python3 -IBS -bb examples.py ./rebuilt
```
