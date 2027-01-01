# Native programs with the application known

[Plan](PLAN.md) · [Earlier Python launch comparison](../RESULTS.md) · [Programs](solvers) · [Reference checks](check.py)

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
