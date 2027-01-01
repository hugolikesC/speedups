# Rounded charges from Go

Sum a cubic expression in an index x and a rounded value y = floor((a·x + b) / d). Supply n, a, b, d and ten integer weights in the order 1, x, y, x², xy, y², x³, x²y, xy², y³. The [limits and example](../../../../docs/rounded.md) are the same as for Python. Both entry points return an independently owned integer or an error.

```go
package main

import (
    "fmt"
    "speedups.local/first/rounded"
)

func main() {
    total, err := rounded.Calculate(5, 1, 13, 5, [10]int64{0, 0, 10, 0, 2})
    if err != nil {
        panic(err)
    }
    fmt.Println(total) // 188
}
```

For JSON, `rounded.Sum` takes a byte slice holding exactly one array such as `[5,1,13,5,[0,0,10,0,2,0,0,0,0,0]]`. The JSON representation requires all ten weights. Use plain integer tokens and at most 65,536 bytes. The calculation uses the [BO method](../../rounded/native/RESULTS.md). A [size-based alternative](../../rounded/native/selection/RESULTS.md) missed its adoption condition.

## Check from this directory

```sh
export GOWORK=off GOTOOLCHAIN=local GOPROXY=off CGO_ENABLED=0
go test .
go vet .
work=$(mktemp -d)
python3 -IBS -bb ../../rounded/native/library_cases.py "$work/cases.txt"
SPEEDUPS_ROUNDED_CASES="$work/cases.txt" go test -count=1 .
```

The optional file exercises 4,992 full JSON requests with exact answers. The regular tests include signed rounding, short random inputs, malformed requests, large values and checks of result independence.
