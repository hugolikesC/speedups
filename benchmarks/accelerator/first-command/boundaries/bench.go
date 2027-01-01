//go:build speedups_study

// Benchmark support for trusted generated arithmetic requests only.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"math/big"
	"os"
	"runtime"
	"time"

	"studies.local/boundaries/edge"
)

type Quartic func(int64, int64, *big.Int, int64, [15]*big.Int) *big.Int

type Line struct{ A, B, D int64 }

type Rule struct {
	U, V int64
	W    *big.Int
}

type request struct {
	Label, Want string
	Order       []int
	N, H        int64
	Rules       []Rule
	Left, Right Line
	Relation    string
	C, Other    [10]int64
}

var names = []string{"D", "G", "R", "V", "AA", "AE", "AM", "AN", "AS", "AY", "BD", "BH", "BJ", "BO", "BP", "BQ", "BT", "BU", "BW", "BY", "CI", "CJ", "CO", "CR"}

func checkedFourth(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	const lim int64 = 1_000_000_000_000_000
	if n < 0 || n > lim || a < -lim || a > lim || d < 1 || d > lim || b == nil || b.CmpAbs(maxB) > 0 {
		panic("line outside callback limits")
	}
	for _, v := range c {
		if v == nil || v.CmpAbs(maxC) > 0 {
			panic("weight outside callback limits")
		}
	}
	return edge.Sum(n, a, b, d, c)
}

var maxB = new(big.Int).Exp(big.NewInt(10), big.NewInt(32), nil)
var maxC = new(big.Int).Exp(big.NewInt(10), big.NewInt(60), nil)

func snapshot(q *request) string {
	data, err := json.Marshal(q)
	if err != nil {
		panic(err)
	}
	return string(data)
}

func verify(q *request, k int) (why string) {
	defer func() {
		if recover() != nil {
			why = "panic or unexpected callback"
		}
	}()
	old := snapshot(q)
	fn := methods[k]
	v := calculate(q, fn, checkedFourth)
	if v == nil || v.String() != q.Want {
		return "incorrect answer"
	}
	if snapshot(q) != old {
		return "input changed"
	}
	another := single()
	after := calculate(&another, fn, checkedFourth)
	if after == nil || after.String() != another.Want || v.String() != q.Want || v == after {
		return "dependent answer"
	}
	return ""
}

func record(q *request) []int64 {
	out := make([]int64, len(q.Order))
	before := snapshot(q)
	for i, k := range q.Order {
		fn := methods[k]
		start := time.Now()
		v := calculate(q, fn, edge.Sum)
		out[i] = time.Since(start).Nanoseconds()
		if v == nil || v.String() != q.Want || snapshot(q) != before {
			panic(q.Label + " " + names[k])
		}
	}
	return out
}

func main() {
	if len(os.Args) != 2 || (os.Args[1] != "check" && os.Args[1] != "time") {
		panic("expected check or time")
	}
	runtime.GOMAXPROCS(1)
	out := bufio.NewWriter(os.Stdout)
	write := func(v any) {
		if err := json.NewEncoder(out).Encode(v); err != nil {
			panic(err)
		}
	}
	write(names)
	failures := map[string]string{}
	seen := 0
	s := bufio.NewScanner(os.Stdin)
	for s.Scan() {
		var q request
		raw := s.Bytes()
		if err := json.Unmarshal(raw, &q); err != nil {
			panic(err)
		}
		if os.Args[1] == "check" {
			for i, key := range names {
				if failures[key] != "" {
					continue
				}
				if why := verify(&q, i); why != "" {
					failures[key] = fmt.Sprintf("%s/%s", q.Label, why)
					q = request{}
					if err := json.Unmarshal(raw, &q); err != nil {
						panic(err)
					}
				}
			}
		} else {
			write(record(&q))
		}
		seen++
	}
	if err := s.Err(); err != nil {
		panic(err)
	}
	if os.Args[1] == "check" {
		write(failures)
	}
	write(seen)
	if err := out.Flush(); err != nil {
		panic(err)
	}
}
