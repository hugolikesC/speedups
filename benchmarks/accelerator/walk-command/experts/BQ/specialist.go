// Package expert forecasts cart positions and signed schedule drift.
package expert

import (
	"math/big"
	"math/bits"
)

const (
	maxFeeder = 8 + 7
	maxPeriod = (48 + 95 + 15) * 60 / 100
)

// A positive base locates a circuit in the flat ring array. For an origin
// d steps before circuit position p, shift = p-d and bias = feeder cost
// minus the circuit prefix cost at p. On the circuit itself d is zero.
type route struct {
	base   int32
	bias   int32
	shift  int8
	depth  uint8
	period uint8
}

// Trace unseen scanners only. Negative bases mark positions in this walk.
// Commit a new circuit if one was found, then inherit its description
// backwards through the feeder, including any existing shared aisle.
func indexPath(origin int, next []int, cost []int64, routes []route, rings []int32) []int32 {
	var path [maxFeeder + maxPeriod]int
	v, count := origin, 0
	for routes[v].base == 0 {
		path[count] = v
		count++
		routes[v].base = -int32(count)
		v = next[v]
	}
	if mark := routes[v].base; mark < 0 {
		first := int(-mark) - 1
		base := int32(len(rings))
		period := uint8(count - first)
		var prefix int32
		for i, scanner := range path[first:count] {
			routes[scanner] = route{base: base, bias: -prefix, shift: int8(i), period: period}
			rings = append(rings, int32(scanner))
			prefix += int32(cost[scanner])
		}
		// Store one signed circuit total immediately after its scanner IDs.
		rings = append(rings, prefix)
		count = first
	}
	desc := routes[v]
	for count > 0 {
		count--
		scanner := path[count]
		desc.depth++
		desc.shift--
		desc.bias += int32(cost[scanner])
		routes[scanner] = desc
	}
	return rings
}

// Solve returns one final scanner and one independent drift per query.
// The route lengths are bounded by the warehouse layout.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	n, m := len(next), len(queries)
	states := make([]int, m)
	sums := make([]*big.Int, m)
	numbers := make([]big.Int, m)
	var words []big.Word
	if bits.UintSize == 64 {
		words = make([]big.Word, m)
	}

	// Every hall has at least min(n,16) scanners. Apply the minimum
	// circuit fraction to get a safe limit for direct walks.
	short := int64(min(n, max(3, min(n, 16)*35/100)))
	var routes []route
	var rings []int32
	for i, q := range queries {
		x, steps := int(q[0]), q[1]
		z := &numbers[i]
		sums[i] = z
		if steps == 0 {
			states[i] = x
			continue
		}
		var r route
		if steps > short {
			if routes == nil {
				routes = make([]route, n)
				// Slot zero is reserved. Each nontrivial hall has room
				// for a circuit total in the space saved by its feeders.
				rings = make([]int32, 1, 1+min(n+1, m*(maxPeriod+1)))
			}
			if routes[x].base == 0 {
				rings = indexPath(x, next, cost, routes, rings)
			}
			r = routes[x]
		}
		var drift int64
		if steps <= short || steps < int64(r.depth) {
			for ; steps > 0; steps-- {
				drift += cost[x]
				x = next[x]
			}
			states[i] = x
		} else {
			period := int64(r.period)
			progress := steps + int64(r.shift)
			laps := progress / period
			pos := progress - laps*period
			base := int(r.base)
			end := int(rings[base+int(pos)])
			states[i] = end
			oneLap := int64(rings[base+int(period)])
			extra := int64(r.bias) - int64(routes[end].bias)
			// Up to 1e15 steps plus a starting offset of at most 93.
			// An absolute mean of 9000 leaves ample signed 64-bit room
			// for both that offset and the bounded prefix adjustment.
			if steps > 9_000_000_000_000 && (oneLap > 9000*period || oneLap < -9000*period) {
				z.Mul(big.NewInt(laps), big.NewInt(oneLap))
				z.Add(z, big.NewInt(extra))
				continue
			}
			drift = laps*oneLap + extra
		}
		if bits.UintSize == 64 {
			// Cap each magnitude at one word so growing a result cannot
			// overwrite its neighbour. The fast path excludes MinInt64.
			if drift < 0 {
				words[i] = big.Word(-drift)
			} else {
				words[i] = big.Word(drift)
			}
			z.SetBits(words[i : i+1 : i+1])
			if drift < 0 {
				z.Neg(z)
			}
		} else {
			z.SetInt64(drift)
		}
	}
	return states, sums
}
