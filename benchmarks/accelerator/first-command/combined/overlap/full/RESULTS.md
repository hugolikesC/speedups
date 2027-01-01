# Calculating an identical request once per packet

[Plan](PLAN.md) · [Grouping experiment](../RESULTS.md) · [Raw times](measurements) · [Implementation](testdata/shared.go) · [Build](build.py)

In memory, Packet 1.1 took 2.059× and 2.070× as long as a version that shares identical work within one packet. The version sharing work won on all 96 modeled demand packets in each pass. Checking packets with no repeats added 1.85% and 1.00% to the average time. Both in-process criteria passed.

From a fresh launch, the original program took 1.047× and 1.063× as long on modeled transfer demand. That saved 4.49% and 5.95%. The first pass missed the required 5% reduction. The distinct-only control was also quicker from launch, even though there was no duplicated calculation to eliminate. Startup variability or other program differences can move a result of this size. We keep the launch result inconclusive and leave Packet 1.1 unchanged.

## What the experiment shares

A packet contains up to 128 complete JSON lines. The program reads the same bounded input and locates the earliest occurrence of each identical line. Every new line goes through the original validator and solver. After a successful calculation, the program records where the answer ends in the output buffer. A later byte-for-byte match copies those bytes through the same output cap. The method cannot share work across different files or launches. There is no saved state.

Splitting stops at 128 requests, but an error in an earlier line still takes priority. A line with different whitespace must go through the ordinary calculation. The build checks error ordering, failed reads and writes, output growth, long inputs, repeats and excess lines. The command withholds results until the whole packet succeeds. The baseline executable matched the release byte for byte.

## Both passes

Measurements use one Apple Silicon Mac. In-process timings start at the call to run with a fresh byte reader and empty output buffer. They include reading, grouping where applicable, checking, calculation and writing every answer. Launch timings include all pipes and process exit. The files may already be in system memory. The 10,368 in-process runs produced 829,440 answers and 1,728 launches produced another 138,240. All output bytes matched the application specialists.

Each number is the mean of per-packet medians, with nine pairs in memory and three at launch. The two passes reverse job and implementation order. Ratios above one favor shared work. The combined rows include both packet sizes. Demand uses synthetic request frequencies. Distinct uses only different lines. Eight cycles the first eight requests.

### In memory

| Pass | Inputs | Size | Model | Packet 1.1 µs | Shared µs | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | both | both | demand | 290.086 | 140.883 | 2.059× | 96 / 0 / 0 | 1.102× | 4.578× |
| 1 | both | both | distinct | 293.114 | 298.526 | 0.982× | 36 / 0 / 60 | 0.608× | 1.210× |
| 1 | both | both | eight | 292.532 | 34.931 | 8.375× | 96 / 0 / 0 | 3.287× | 14.888× |
| 1 | initial | 32 | demand | 113.118 | 75.073 | 1.507× | 24 / 0 / 0 | 1.102× | 2.273× |
| 1 | initial | 32 | distinct | 112.818 | 114.026 | 0.989× | 9 / 0 / 15 | 0.900× | 1.050× |
| 1 | initial | 32 | eight | 118.354 | 32.608 | 3.630× | 24 / 0 / 0 | 3.287× | 3.846× |
| 1 | initial | 128 | demand | 462.365 | 204.778 | 2.258× | 24 / 0 / 0 | 1.522× | 4.578× |
| 1 | initial | 128 | distinct | 458.974 | 457.038 | 1.004× | 10 / 0 / 14 | 0.886× | 1.210× |
| 1 | initial | 128 | eight | 456.694 | 37.396 | 12.212× | 24 / 0 / 0 | 9.916× | 13.820× |
| 1 | transfer | 32 | demand | 114.438 | 75.979 | 1.506× | 24 / 0 / 0 | 1.172× | 4.026× |
| 1 | transfer | 32 | distinct | 113.472 | 115.387 | 0.983× | 7 / 0 / 17 | 0.914× | 1.031× |
| 1 | transfer | 32 | eight | 120.687 | 32.613 | 3.701× | 24 / 0 / 0 | 3.535× | 3.988× |
| 1 | transfer | 128 | demand | 470.424 | 207.701 | 2.265× | 24 / 0 / 0 | 1.429× | 4.254× |
| 1 | transfer | 128 | distinct | 487.193 | 507.653 | 0.960× | 10 / 0 / 14 | 0.608× | 1.076× |
| 1 | transfer | 128 | eight | 474.391 | 37.106 | 12.785× | 24 / 0 / 0 | 11.304× | 14.888× |
| 2 | both | both | demand | 272.803 | 131.769 | 2.070× | 96 / 0 / 0 | 1.074× | 4.706× |
| 2 | both | both | distinct | 278.962 | 281.743 | 0.990× | 31 / 1 / 64 | 0.814× | 1.180× |
| 2 | both | both | eight | 281.494 | 33.257 | 8.464× | 96 / 0 / 0 | 3.519× | 15.042× |
| 2 | initial | 32 | demand | 108.420 | 72.267 | 1.500× | 24 / 0 / 0 | 1.074× | 2.294× |
| 2 | initial | 32 | distinct | 107.682 | 108.524 | 0.992× | 6 / 0 / 18 | 0.944× | 1.056× |
| 2 | initial | 32 | eight | 108.771 | 29.253 | 3.718× | 24 / 0 / 0 | 3.519× | 4.040× |
| 2 | initial | 128 | demand | 428.648 | 186.717 | 2.296× | 24 / 0 / 0 | 1.542× | 4.706× |
| 2 | initial | 128 | distinct | 450.478 | 453.304 | 0.994× | 8 / 0 / 16 | 0.883× | 1.180× |
| 2 | initial | 128 | eight | 428.693 | 34.762 | 12.332× | 24 / 0 / 0 | 11.054× | 12.921× |
| 2 | transfer | 32 | demand | 111.564 | 73.481 | 1.518× | 24 / 0 / 0 | 1.174× | 4.095× |
| 2 | transfer | 32 | distinct | 111.481 | 111.710 | 0.998× | 9 / 1 / 14 | 0.966× | 1.035× |
| 2 | transfer | 32 | eight | 120.160 | 31.802 | 3.778× | 24 / 0 / 0 | 3.628× | 4.156× |
| 2 | transfer | 128 | demand | 442.578 | 194.609 | 2.274× | 24 / 0 / 0 | 1.558× | 4.221× |
| 2 | transfer | 128 | distinct | 446.207 | 453.432 | 0.984× | 8 / 0 / 16 | 0.814× | 1.046× |
| 2 | transfer | 128 | eight | 468.351 | 37.212 | 12.586× | 24 / 0 / 0 | 10.737× | 15.042× |

### From launch

| Pass | Inputs | Size | Model | Packet 1.1 ms | Shared ms | Ratio | Wins / ties / losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | transfer | both | demand | 9.700 | 9.264 | 1.047× | 33 / 0 / 15 | 0.753× | 1.452× |
| 1 | transfer | both | distinct | 10.292 | 9.524 | 1.081× | 33 / 0 / 15 | 0.760× | 3.556× |
| 1 | transfer | both | eight | 9.655 | 8.786 | 1.099× | 40 / 0 / 8 | 0.768× | 1.437× |
| 1 | transfer | 32 | demand | 9.208 | 8.890 | 1.036× | 17 / 0 / 7 | 0.753× | 1.348× |
| 1 | transfer | 32 | distinct | 10.428 | 8.958 | 1.164× | 20 / 0 / 4 | 0.760× | 3.556× |
| 1 | transfer | 32 | eight | 9.292 | 8.695 | 1.069× | 19 / 0 / 5 | 0.768× | 1.380× |
| 1 | transfer | 128 | demand | 10.191 | 9.638 | 1.057× | 16 / 0 / 8 | 0.802× | 1.452× |
| 1 | transfer | 128 | distinct | 10.155 | 10.091 | 1.006× | 13 / 0 / 11 | 0.795× | 1.154× |
| 1 | transfer | 128 | eight | 10.019 | 8.877 | 1.129× | 21 / 0 / 3 | 0.836× | 1.437× |
| 2 | transfer | both | demand | 9.709 | 9.131 | 1.063× | 39 / 0 / 9 | 0.758× | 1.275× |
| 2 | transfer | both | distinct | 9.977 | 9.408 | 1.061× | 36 / 0 / 12 | 0.896× | 1.318× |
| 2 | transfer | both | eight | 9.706 | 8.694 | 1.116× | 43 / 0 / 5 | 0.878× | 1.530× |
| 2 | transfer | 32 | demand | 9.654 | 9.325 | 1.035× | 18 / 0 / 6 | 0.758× | 1.164× |
| 2 | transfer | 32 | distinct | 9.581 | 9.186 | 1.043× | 17 / 0 / 7 | 0.913× | 1.196× |
| 2 | transfer | 32 | eight | 9.351 | 8.677 | 1.078× | 19 / 0 / 5 | 0.878× | 1.372× |
| 2 | transfer | 128 | demand | 9.764 | 8.938 | 1.092× | 21 / 0 / 3 | 0.940× | 1.275× |
| 2 | transfer | 128 | distinct | 10.373 | 9.630 | 1.077× | 19 / 0 / 5 | 0.896× | 1.318× |
| 2 | transfer | 128 | eight | 10.061 | 8.711 | 1.155× | 24 / 0 / 0 | 1.029× | 1.530× |

## Repeat the study

From this directory use Python 3.10 or newer. To collect new timings use Go 1.23 or later with the repository's local modules. The recorded executable fingerprints are specific to this build.

```sh
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3 -IBS -bb build.py "$work"
for mode in call launch
do
  for turn in 1 2
  do
    python3 -IBS -bb experiment.py "$mode" "$work" --turn "$turn" --dest "$work/$mode-$turn.jsonl"
  done
done
```
