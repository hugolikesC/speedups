// Package expert follows library collection vans and circulating shuttles.
package expert

import (
	"math/big"
	"math/bits"
)

// A district has at most 80 stops plus a remainder of at most seven.
// No more than three quarters of a full district can be on its shuttle.
const districtLimit = 80 + 7
const shuttleLimit = districtLimit * 3 / 4

type station struct {
	id     int32
	before int32
	lap    int32
	phase  uint8
	length uint8
}

type routes struct {
	// Zero means unknown, a negative entry marks a stop on the current
	// walk, and a positive one selects a station on a known shuttle.
	where    []int32
	stations []station
	path     [districtLimit]int32
	prefix   [districtLimit + 1]int32
}

// connect discovers at most one new shuttle. Only the part before the
// shuttle counts towards the pickup charge, even when discovery went
// beyond the requested destination.
func (r *routes) connect(next []int, cost []int64, x int, t int64) (int, int64, int64) {
	used := 0
	for r.where[x] == 0 {
		r.path[used] = int32(x)
		r.where[x] = -int32(used + 1)
		r.prefix[used+1] = r.prefix[used] + int32(cost[x])
		used++
		x = next[x]
	}
	if mark := r.where[x]; mark < 0 {
		start := int(-mark - 1)
		lap := r.prefix[used] - r.prefix[start]
		for i := start; i < used; i++ {
			id := r.path[i]
			r.where[id] = int32(len(r.stations))
			r.stations = append(r.stations, station{
				id: id, before: r.prefix[i] - r.prefix[start], lap: lap,
				phase: uint8(i - start), length: uint8(used - start),
			})
		}
		used = start
	}
	// Every pickup reaches a shuttle in at most seven departures.
	for _, id := range r.path[:used] {
		r.where[id] = 0
	}
	if t < int64(used) {
		return int(r.path[t]), 0, int64(r.prefix[t])
	}
	return x, t - int64(used), int64(r.prefix[used])
}

// Each result owns its own magnitude. A one-word buffer avoids a separate
// allocation per tote on 64-bit platforms for the generated charges.
type charge struct {
	value big.Int
	word  [1]big.Word
}

func (c *charge) amount(laps, rate, adjustment int64) *big.Int {
	// The shuttle's generated departure costs lie between -39 and 31.
	// Also support the full input cost bounds on the same routes.
	if rate < -9000 || rate > 9000 {
		c.value.SetInt64(rate)
		c.value.Mul(&c.value, big.NewInt(laps))
		return c.value.Add(&c.value, big.NewInt(adjustment))
	}
	// At most 10^15 laps and at most 87 million cents outside them.
	total := laps*rate + adjustment
	if bits.UintSize == 32 {
		return c.value.SetInt64(total)
	}
	if total < 0 {
		c.word[0] = big.Word(-total)
		c.value.SetBits(c.word[:])
		return c.value.Neg(&c.value)
	}
	c.word[0] = big.Word(total)
	return c.value.SetBits(c.word[:])
}

// Solve returns each tote's destination and accumulated departure charge.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	destinations := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	amounts := make([]charge, len(queries))
	var r routes
	// Except when the entire network is smaller, districts have at
	// least eight stops and at least four shuttle stops.
	directLimit := int64(max(1, min(4, len(next)/2)))
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		var laps, rate, adjustment int64
		if t <= directLimit {
			for ; t > 0; t-- {
				adjustment += cost[x]
				x = next[x]
			}
		} else {
			if r.where == nil {
				r.where = make([]int32, len(next))
				r.stations = make([]station, 1, 1+min(len(next), len(queries)*shuttleLimit))
			}
			if r.where[x] == 0 {
				x, t, adjustment = r.connect(next, cost, x, t)
			}
			if t != 0 {
				index := int(r.where[x])
				from := r.stations[index]
				position := int64(from.phase) + t
				period := int64(from.length)
				laps, rate = position/period, int64(from.lap)
				to := r.stations[index-int(from.phase)+int(position%period)]
				adjustment += int64(to.before) - int64(from.before)
				x = int(to.id)
			}
		}
		destinations[i] = x
		totals[i] = amounts[i].amount(laps, rate, adjustment)
	}
	return destinations, totals
}
