// Package expert forecasts drift on local water-meter circuits.
package expert

import "math/big"

// A regular district has at most 240 meters. The last one can absorb
// another 39. These bounds apply to every seed, including a short final route.
const maxDistrict = 240 + 39

// A street and its entry prefix visit disjoint meters. At one million
// per departure, either their signed difference or any circuit prefix
// has magnitude at most 279 million, so int32 is sufficient.
const maxCorrection = maxDistrict * 1_000_000

type address struct {
	route    int32 // zero unseen, negative active walk, positive circuit number
	phase    int16 // circuit entry index minus the length of the approach
	approach int16
	bias     int32 // approach cost minus the prefix at the entry
}

type stop struct {
	meter  int32
	before int32
}

type circuit struct {
	order    []stop
	lap      int64
	safeLaps int64
}

// Nearby meter numbers share a page. Sparse batches need not allocate
// a full table of address records for unrequested districts.
const pageSize = 256

type routes struct {
	pages   []*[pageSize]address
	circles []circuit
}

func (r *routes) at(x int) *address {
	page := x / pageSize
	if r.pages[page] == nil {
		r.pages[page] = new([pageSize]address)
	}
	return &r.pages[page][x%pageSize]
}

// Discover each meter once. A street can meet either a previously indexed
// suffix or its own walk. In the latter case the repeated suffix is a circuit.
func (r *routes) discover(next []int, cost []int64, x int) {
	var path [maxDistrict]int
	size := 0
	loc := r.at(x)
	for loc.route == 0 {
		path[size] = x
		size++
		loc.route = -int32(size)
		x = next[x]
		loc = r.at(x)
	}
	if loc.route < 0 {
		start := -int(loc.route) - 1
		route := int32(len(r.circles) + 1)
		order := make([]stop, size-start)
		var sum int64
		for i, v := range path[start:size] {
			order[i] = stop{int32(v), int32(sum)}
			*r.at(v) = address{route: route, phase: int16(i), bias: -int32(sum)}
			sum += cost[v]
		}
		// Leave room for both prefix corrections even for larger legal
		// charges than those in the meter model.
		price := sum
		if price < 0 {
			price = -price
		}
		limit := int64(1<<63 - 1)
		if price != 0 {
			limit = (limit - 2*maxCorrection) / price
		}
		r.circles = append(r.circles, circuit{order, sum, limit})
		size = start
	}

	// Prepending a departure moves the phase back by one and adds its fee.
	prefix := *loc
	for i := size - 1; i >= 0; i-- {
		v := path[i]
		prefix.approach++
		prefix.phase--
		prefix.bias += int32(cost[v])
		*r.at(v) = prefix
	}
}

// Each answer can use its own private word for the usual signed total.
// math/big can grow the result beyond this storage when necessary.
type answer struct {
	sum  big.Int
	word [1]big.Word
}

// Solve returns the next unread meter and total seconds over allowance.
// It assumes the district and verification street sizes of the meter model.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	ends := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	storage := make([]answer, len(queries))
	var index routes
	// Every district under 24 meters is a single circuit. All larger
	// districts keep at least three fifths of their meters on the circuit.
	short := int64(min(8, len(next)))
	for i, q := range queries {
		meter, ticks := int(q[0]), q[1]
		out := &storage[i].sum
		out.SetBits(storage[i].word[:0])
		totals[i] = out
		if ticks > short {
			if index.pages == nil {
				index.pages = make([]*[pageSize]address, (len(next)+pageSize-1)/pageSize)
			}
			loc := index.at(meter)
			if loc.route == 0 {
				index.discover(next, cost, meter)
			}
			if ticks >= int64(loc.approach) {
				ring := &index.circles[loc.route-1]
				position := ticks + int64(loc.phase)
				length := int64(len(ring.order))
				laps := position / length
				final := ring.order[position%length]
				ends[i] = int(final.meter)
				extra := int64(loc.bias) + int64(final.before)
				if laps <= ring.safeLaps {
					out.SetInt64(laps*ring.lap + extra)
				} else {
					out.Mul(big.NewInt(laps), big.NewInt(ring.lap))
					out.Add(out, big.NewInt(extra))
				}
				continue
			}
		}

		// A short handover or a request ending on a verification street
		// needs at most 19 literal departures, all before the first repeat.
		var sum int64
		for ; ticks > 0; ticks-- {
			sum += cost[meter]
			meter = next[meter]
		}
		ends[i] = meter
		out.SetInt64(sum)
	}
	return ends, totals
}
