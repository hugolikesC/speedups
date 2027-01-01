// Additional check at higher time resolution. Build alongside the original
// driver with the timed call redirected to sequence. Keep screening unchanged.
package main

import (
	"maps"
	"math/big"
	"slices"
	"time"
)

const calls = 64

func (c *task) sequence(index int) (elapsed int64, failure string) {
	if len(solvers) > 0 {
		f := solvers[index]
		var out [calls]*big.Int
		start := time.Now()
		for i := range out {
			out[i] = f(c.N, c.Guard, c.Op, c.Yes, c.No)
		}
		elapsed = time.Since(start).Nanoseconds()
		for _, v := range out {
			if v == nil || v.Cmp(c.price) != 0 {
				return elapsed, "amount"
			}
		}
		return elapsed, ""
	}
	var tokens [calls][]string
	var ok [calls]bool
	for i := range tokens {
		tokens[i] = slices.Clone(c.Tokens)
	}
	if len(separators) > 0 {
		f := separators[index]
		var out [calls]Parts
		start := time.Now()
		for i := range out {
			out[i], ok[i] = f(tokens[i])
		}
		elapsed = time.Since(start).Nanoseconds()
		for i, v := range out {
			if !sameComponents(c.parts, v, ok[i]) {
				return elapsed, "structure"
			}
		}
	} else {
		f := readers[index]
		var p [calls]map[string]int64
		var out [calls]Poly
		for i := range p {
			p[i] = maps.Clone(c.Params)
		}
		start := time.Now()
		for i := range out {
			out[i], ok[i] = f(tokens[i], p[i], c.Grid)
		}
		elapsed = time.Since(start).Nanoseconds()
		for i, v := range out {
			if !maps.Equal(c.Params, p[i]) {
				return elapsed, "parameter mutation"
			}
			if ok[i] != (c.expected != nil) {
				return elapsed, "validity"
			}
			if ok[i] {
				var coeff [13]int64
				copy(coeff[:], v.C[:])
				coeff[10], coeff[11], coeff[12] = v.A, v.B, v.D
				if coeff != *c.expected {
					return elapsed, "coefficient"
				}
			}
		}
	}
	for _, t := range tokens {
		if !slices.Equal(c.Tokens, t) {
			return elapsed, "token mutation"
		}
	}
	return elapsed, ""
}
