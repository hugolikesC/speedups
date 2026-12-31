// Package expert forecasts signed appointment balances on maintenance circuits.
package expert

import (
	"math/big"
	"math/bits"
)

// A crew has at most 10 * 20 appointments plus a final group of up to three.
const maxCrew = 203

type visit struct {
	node   int32
	prefix int32
}

type location struct {
	base     int32 // one plus the circuit start, zero if new, negative on the active path
	lap      int32
	prefix   int32 // prefix at entry minus the outstanding work before entry
	length   uint8
	phase    uint8
	distance uint8
}

// Discover just the requested path. On exit every discovered node refers
// to a permanent circuit, even if the walk met a previously mapped backlog.
func discover(start int, next []int, cost []int64, index []location, circuits []visit) []visit {
	var path [maxCrew]int
	u, count := start, 0
	for index[u].base == 0 {
		path[count] = u
		count++
		index[u].base = -int32(count)
		u = next[u]
	}
	if index[u].base < 0 {
		first := -int(index[u].base) - 1
		loop := path[first:count]
		base := len(circuits)
		var lap int32
		for _, v := range loop {
			circuits = append(circuits, visit{int32(v), lap})
			lap += int32(cost[v])
		}
		for phase, v := range loop {
			index[v] = location{
				base: int32(base + 1), lap: lap, prefix: circuits[base+phase].prefix,
				length: uint8(len(loop)), phase: uint8(phase),
			}
		}
		count = first
	}
	entry := index[u]
	for count > 0 {
		count--
		v := path[count]
		entry.distance++
		entry.prefix -= int32(cost[v])
		index[v] = entry
	}
	return circuits
}

// Both arguments whose magnitudes are taken are bounded by two route sums.
func magnitude(x int64) uint64 {
	if x < 0 {
		return uint64(-x)
	}
	return uint64(x)
}

func balance(z *big.Int, laps, lap, delta int64) {
	hi, lo := bits.Mul64(uint64(laps), magnitude(lap))
	if hi == 0 && lo <= uint64(1<<63-1)-magnitude(delta) {
		z.SetInt64(laps*lap + delta)
		return
	}
	var term big.Int
	z.SetInt64(laps)
	z.Mul(z, term.SetInt64(lap))
	z.Add(z, term.SetInt64(delta))
}

// Solve follows the supplied shuffled circuits with short one-off lists.
// All tables and independently mutable answer integers belong to this call.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	ends := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	values := make([]big.Int, len(queries))
	var index []location
	var circuits []visit
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		z := &values[i]
		totals[i] = z
		if t == 0 {
			ends[i] = x
			continue
		}
		if t == 1 {
			ends[i] = next[x]
			z.SetInt64(cost[x])
			continue
		}
		if index == nil {
			index = make([]location, len(next))
			circuits = make([]visit, 0, min(len(next), maxCrew*len(queries)))
		}
		if index[x].base == 0 {
			circuits = discover(x, next, cost, index, circuits)
		}
		loc := index[x]
		if t < int64(loc.distance) {
			// A query ending inside a catch-up list takes at most six steps.
			var total int64
			for ; t > 0; t-- {
				total += cost[x]
				x = next[x]
			}
			ends[i] = x
			z.SetInt64(total)
			continue
		}
		span := int64(loc.phase) + t - int64(loc.distance)
		length := int64(loc.length)
		laps, phase := span/length, span%length
		destination := circuits[int(loc.base)-1+int(phase)]
		ends[i] = int(destination.node)
		balance(z, laps, int64(loc.lap), int64(destination.prefix)-int64(loc.prefix))
	}
	return ends, totals
}
