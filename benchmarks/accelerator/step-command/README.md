# One compiled command for a repeating schedule

The [installed Python comparison](../periodic/LAUNCH.md) found a 4.86× and 4.18× total advantage over a direct loop at two million steps. There was little daylight between the automatic solver and a general matrix method over a whole process. This experiment asks how much a native program can change that first-use cost.

[Download Speedups Step](https://github.com/hugolikesC/speedups/releases/tag/step-v1.0.0) · [Distribution guide](RELEASE.md) · [4,000-character report](SUMMARY.md) · [Full results](RESULTS.md) · [Reproduce](REPLAY.md)

The release first tries [CO](engines/CO/README.md) and uses [AS](engines/AS/README.md) for jobs outside its checked arithmetic. Across 96 reserved jobs, the installed Python release took 4.35× and 3.88× the total time of the selected command. AS alone came close in both passes.

## Try the command

A single file holds a JSON array containing the initial state, ordered schedule and tick count. Use `-` for standard input. From this directory with Go 1.23 or newer, build the current version with the standard library.

```sh
out=$(mktemp -d)
GOTOOLCHAIN=local GOPROXY=off CGO_ENABLED=0 go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$out/speedups-step" ./cmd/step
printf '%s\n' '[[10,0],[[[1,0,3],[1,1,3]],[[1,0,-1],[1,1,-1]]],3]' | "$out/speedups-step" -
```

Output is `[15,40]` followed by a newline. Starting at ten items, the first shift receives three and the second dispatches one. A third shift restarts the schedule and receives three. The other field adds the end-of-shift stocks 13, 12 and 15.

Each step reads all old state fields before updating them simultaneously. Each row gives one coefficient for every old field, then the constant term. See [the calculation](../../../docs/periodic.md) for interpretation and assumptions.

* Use one to 16 state fields and one to 16 steps. Every step has one row per field. Values, offsets and coefficients are integers with magnitude at most one million.
* Use zero to 10¹⁵ individual steps. A partial last period uses the corresponding prefix.
* Only arrays and signed decimal integers are accepted, with ordinary JSON whitespace. Input can occupy at most 128 KiB. The [reader](command/run.go) rejects invalid dimensions, nulls, fractional values, exponents and extra data.
* Use bounded growth. The calculation may refuse a state or power longer than 4,096 bits. A small final answer need not imply all intermediate powers are small. A refusal writes a diagnostic to standard error with a nonzero exit code.
* Outputs can exceed 64 bits. Read them with an arbitrary-precision integer parser. A reader converting JSON numbers to floating point may lose information.

## Earlier pilot

The pilot combined the early [BT](engines/BT/README.md) checked solver with [AA](engines/AA/README.md) for arbitrary precision. It produced the expected output in 856 fresh processes, including 704 cross-language regressions, 56 extra long-run examples and 96 familiar jobs. Those were correctness checks. They do not measure speed.

The [source of the examples](cases.py) reuses the independent Python reference, literal loops and earlier specialist functions. The 704 regression inputs include 384 short random schedules, 192 earlier hand-designed cases, 64 long tests and 64 boundary translations. Each development job uses one of the 24 earlier workloads with a new seed and one of four horizons. The 24 reserved applications are [available here](new).
