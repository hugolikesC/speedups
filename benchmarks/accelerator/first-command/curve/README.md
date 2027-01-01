# Curve as a Go library

`curve.Sum(data)` reads one JSON request and returns an independently owned `*big.Int` or an error. The implementation holds no cross-call state and does not retain the input slice. The caller can use the same data after the call. The [grammar and limits](../../piecewise/command/RELEASE.md) are identical to the original command.

```go
package main

import (
    "fmt"
    "speedups.local/first/curve"
)

func main() {
    result, err := curve.Sum([]byte(`[12,["if","<",0,1,-10,["*",2,"x"],25]]`))
    if err != nil {
        panic(err)
    }
    fmt.Println(result)
}
```

The answer is 140. This example assumes the module in this checkout or a local replacement for it. The library depends only on the Go standard library. See [implementation checks](../fast-curve/README.md) and [the executable entry point](../cmd/curve).
