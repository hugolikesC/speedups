# Native programs with the application known

[Results](RESULTS.md) · [Plan](PLAN.md) · [Earlier Python launch comparison](../RESULTS.md) · [Programs](solvers) · [Reference checks](check.py)

Can the general solver beat a native program that knows the exact formula for each job? These 24 functions serve only as benchmark controls. They assume the precise layouts produced by the [application generators](../../applications) and a length from 8 through 200,000. The input selects a formula outside the timer when constructing the command line. The lookup itself is timed.

The specialist runner is for trusted generated files only. It skips general validation, uses application-specific integer bounds and can fail or silently return a wrong answer on anything else. Use [Curve](../RELEASE.md) for general supported input.

## Build and check

Run from this directory with local Go 1.23 or newer and Python 3.10 or newer. Place generated binaries outside the checkout.

```sh
export GOTOOLCHAIN=local CGO_ENABLED=0 GOPROXY=off
work=$(mktemp -d)
(cd solvers && go vet *.go && go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$work/control" *.go)
go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$work/curve" ../main.go
python3 -IBS -bb check.py "$work/control"
```

The check covers 24,000 cases. For each program 25 lengths and 24 seeds supply 600 cases. A fixed random sequence adds 400 more. The checked Python function and a separate sign-search reference must agree with the tailored Python formula and the Go output. For lengths up to 512 the direct application loop must also match. A passing sample says nothing about malformed data.

## Native process comparison

In [3,840 fresh processes](RESULTS.md), the released Curve command took 1.5% and 2.0% longer overall than the Go program that already knew the application. Both spent close to the time required to start the control, read the file and print just the length. Running Curve with one scheduler processor also fell short of the planned 10% threshold. The experiment does not justify changing the default or writing bespoke native formulas solely for this workload.

After the build above, check the records or repeat the launches with the following commands. The archive used the exact [1.0.0 Curve binary](https://github.com/hugolikesC/speedups/releases/tag/curve-v1.0.0) and the control built with Go 1.27.5 on Apple Silicon. New measurements go in separate files.

```sh
python3 -IBS -bb audit.py verify
python3.13 -IBS -bb audit.py measure --turn 1 --curve "$work/curve" --control "$work/control" --dest local-1.jsonl
python3.15 -IBS -bb audit.py measure --turn 2 --curve "$work/curve" --control "$work/control" --dest local-2.jsonl
```

## Matched scope

The earlier Python comparison included interpreter startup. This study gives both implementations the same Go toolchain and uses the same commands for short and long jobs. Each recorded binary is identified in the first line of the two data files. Separate the first process for an existing executable from the first time an operating system has encountered that executable. This test measures the former.
