// Measure pure quartic calculations on the generated integer problems.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"math/big"
	"os"
	"runtime"
	"time"
)

type function func(int64, int64, *big.Int, int64, [15]*big.Int) *big.Int

var methods = []function{fourthD, fourthG, fourthR, fourthV, fourthAA, fourthAE, fourthAM, fourthAN, fourthAS, fourthAY, fourthBD, fourthBH, fourthBJ, fourthBO, fourthBP, fourthBQ, fourthBT, fourthBU, fourthBW, fourthBY, fourthCI, fourthCJ, fourthCO, fourthCR}
var names = []string{"D", "G", "R", "V", "AA", "AE", "AM", "AN", "AS", "AY", "BD", "BH", "BJ", "BO", "BP", "BQ", "BT", "BU", "BW", "BY", "CI", "CJ", "CO", "CR"}

type request struct {
	Label   string
	N, A, D int64
	B       string
	C       [15]string
	Want    string
	Order   []int
}

type input struct {
	n, a, d int64
	b       *big.Int
	c       [15]*big.Int
}

func exact(text string) *big.Int {
	v, ok := new(big.Int).SetString(text, 10)
	if !ok {
		panic(text)
	}
	return v
}

func makeInput(q *request) input {
	x := input{n: q.N, a: q.A, d: q.D, b: exact(q.B)}
	for i, s := range q.C {
		x.c[i] = exact(s)
	}
	return x
}

func unchanged(q *request, x input, answer *big.Int) bool {
	if answer == nil || answer == x.b || x.b.String() != q.B || answer.String() != q.Want {
		return false
	}
	for i, v := range x.c {
		if v == answer || v.String() != q.C[i] {
			return false
		}
	}
	return true
}

func verify(q *request, k int) (why string) {
	defer func() {
		if recover() != nil {
			why = "exception"
		}
	}()
	x := makeInput(q)
	fn := methods[k]
	value := fn(x.n, x.a, x.b, x.d, x.c)
	if !unchanged(q, x, value) {
		return "answer or inputs"
	}
	// All coefficients and the offset alias the same zero for this extra call.
	zero := new(big.Int)
	var terms [15]*big.Int
	for i := range terms {
		terms[i] = zero
	}
	next := fn(9, -11, zero, 3, terms)
	if next == nil || next.Sign() != 0 || next == zero || zero.Sign() != 0 || !unchanged(q, x, value) {
		return "independence"
	}
	return ""
}

func record(q *request) []int64 {
	x := makeInput(q)
	result := make([]int64, len(q.Order))
	for i, k := range q.Order {
		fn := methods[k]
		start := time.Now()
		answer := fn(x.n, x.a, x.b, x.d, x.c)
		result[i] = time.Since(start).Nanoseconds()
		if !unchanged(q, x, answer) {
			panic(q.Label + " " + names[k])
		}
	}
	return result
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
	seen := 0
	failures := map[string]string{}
	s := bufio.NewScanner(os.Stdin)
	for s.Scan() {
		var q request
		if err := json.Unmarshal(s.Bytes(), &q); err != nil {
			panic(err)
		}
		if os.Args[1] == "check" {
			for i, key := range names {
				if failures[key] != "" {
					continue
				}
				if why := verify(&q, i); why != "" {
					failures[key] = fmt.Sprintf("%s/%s", q.Label, why)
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
