// Measure only the selected arithmetic function on a fresh input. Validate
// returned values and recheck the input immediately after stopping the clock.
package main

import (
	"encoding/json"
	"fmt"
	"maps"
	"math/big"
	"os"
	"runtime"
	"slices"
	"time"
)

type Poly struct {
	C       [10]int64
	A, B, D int64
}
type Check struct {
	L, R []string
	Op   string
}
type Parts struct {
	Then, Else []string
	Grid       bool
	Checks     []Check
}
type polynomial func([]string, map[string]int64, bool) (Poly, bool)
type pricing func(int64, [3]int64, string, [4]int64, [4]int64) *big.Int
type structure func([]string) (Parts, bool)

// The build driver binds the appropriate list of functions in a separate file.
var readers []polynomial
var solvers []pricing
var separators []structure

type task struct {
	Tokens   []string
	Params   map[string]int64
	Grid     bool
	N        int64
	Guard    [3]int64
	Op       string
	Yes, No  [4]int64
	Want     json.RawMessage
	Order    []int
	expected *[13]int64
	price    *big.Int
	parts    *Parts
}

type request struct {
	Cases  []task
	Screen bool
}

type observation struct {
	Failures map[int]string
	Times    [][]int64
	Runtime  string
	Platform string
}

func (c *task) prepare() error {
	if len(readers) > 0 {
		return json.Unmarshal(c.Want, &c.expected)
	}
	if len(separators) > 0 {
		return json.Unmarshal(c.Want, &c.parts)
	}
	var decimal string
	if err := json.Unmarshal(c.Want, &decimal); err != nil {
		return err
	}
	var ok bool
	c.price, ok = new(big.Int).SetString(decimal, 10)
	if !ok {
		return fmt.Errorf("invalid reference")
	}
	return nil
}

func sameComponents(want *Parts, out Parts, ok bool) bool {
	if want == nil {
		return !ok
	}
	if !ok || out.Grid != want.Grid || !slices.Equal(out.Then, want.Then) ||
		!slices.Equal(out.Else, want.Else) || len(want.Checks) != len(out.Checks) {
		return false
	}
	for j, ref := range want.Checks {
		got := out.Checks[j]
		if got.Op != ref.Op || !slices.Equal(got.L, ref.L) || !slices.Equal(got.R, ref.R) {
			return false
		}
	}
	return true
}

func (c *task) sample(index int) (elapsed int64, failure string) {
	defer func() {
		if recover() != nil {
			failure = "panic"
		}
	}()
	if len(solvers) > 0 {
		calc := solvers[index]
		start := time.Now()
		value := calc(c.N, c.Guard, c.Op, c.Yes, c.No)
		elapsed = time.Since(start).Nanoseconds()
		if value == nil || value.Cmp(c.price) != 0 {
			failure = "amount"
		}
		return
	}
	tokens := slices.Clone(c.Tokens)
	if len(separators) > 0 {
		split := separators[index]
		start := time.Now()
		value, ok := split(tokens)
		elapsed = time.Since(start).Nanoseconds()
		if !sameComponents(c.parts, value, ok) {
			failure = "structure"
		}
	} else {
		read := readers[index]
		inputs := maps.Clone(c.Params)
		start := time.Now()
		value, ok := read(tokens, inputs, c.Grid)
		elapsed = time.Since(start).Nanoseconds()
		if ok != (c.expected != nil) {
			if ok {
				failure = "accepted"
			} else {
				failure = "declined"
			}
		} else if ok {
			var coeff [13]int64
			copy(coeff[:], value.C[:])
			coeff[10], coeff[11], coeff[12] = value.A, value.B, value.D
			if coeff != *c.expected {
				failure = "coefficients"
			}
		}
		if !maps.Equal(c.Params, inputs) {
			failure = "parameter mutation"
		}
	}
	if !slices.Equal(tokens, c.Tokens) {
		failure = "token mutation"
	}
	return
}

func main() {
	runtime.GOMAXPROCS(1)
	var req request
	if err := json.NewDecoder(os.Stdin).Decode(&req); err != nil {
		panic(err)
	}
	result := observation{Failures: make(map[int]string), Runtime: runtime.Version(),
		Platform: runtime.GOOS + "/" + runtime.GOARCH}
	for pos, c := range req.Cases {
		if err := c.prepare(); err != nil {
			panic(err)
		}
		if req.Screen {
			for i := 0; i < len(readers)+len(solvers)+len(separators); i++ {
				if _, failed := result.Failures[i]; failed {
					continue
				}
				if _, reason := c.sample(i); reason != "" {
					result.Failures[i] = fmt.Sprintf("%d %s", pos, reason)
				}
			}
			continue
		}
		times := make([]int64, len(c.Order))
		for i, index := range c.Order {
			elapsed, reason := c.sample(index)
			if reason != "" {
				panic(fmt.Sprintf("method %d job %d %s", index, pos, reason))
			}
			times[i] = elapsed
		}
		result.Times = append(result.Times, times)
	}
	if err := json.NewEncoder(os.Stdout).Encode(result); err != nil {
		panic(err)
	}
}
