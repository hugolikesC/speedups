package expert

import (
	"math/big"
	"math/bits"
)

// A run advances by one until its last stage leaves the interval.
// seconds includes the cost of that last departure.
type suffix struct {
	end     int
	seconds int64
}

// Runs use absolute stage IDs. The query's own counter is wholly inside
// the window, so a cut through a neighboring counter cannot affect it.
func indexRuns(next []int, cost []int64, runs []suffix, origin int) {
	end := origin + len(runs)
	next, cost = next[origin:end], cost[origin:end]
	tail := suffix{end: end}
	for i := len(runs) - 1; i >= 0; i-- {
		if next[i] != origin+i+1 {
			tail = suffix{end: origin + i + 1}
		}
		tail.seconds += cost[i]
		runs[i] = tail
	}
}

// Each result owns a single word for the common case. SetBits shares
// only that word, with capacity one, never a neighbor's storage.
type answer struct {
	value big.Int
	word  [1]big.Word
}

// Only called on a fresh answer with an argument strictly above MinInt64.
func (a *answer) small(v int64) {
	if bits.UintSize == 32 {
		a.value.SetInt64(v)
		return
	}
	if v < 0 {
		a.word[0] = big.Word(-v)
		a.value.SetBits(a.word[:])
		a.value.Neg(&a.value)
	} else if v != 0 {
		a.word[0] = big.Word(v)
		a.value.SetBits(a.word[:])
	}
}

func (a *answer) total(turns, cycle, partial int64) {
	// The partial consists of at most two intervals of up to n edges.
	// Each interval fits in int64. The whole-cycle product need not.
	const limit = 1<<63 - 1 - 2*200000*1000000
	magnitude := cycle
	if magnitude < 0 {
		magnitude = -magnitude
	}
	hi, lo := bits.Mul64(uint64(turns), uint64(magnitude))
	if hi == 0 && lo <= limit {
		product := int64(lo)
		if cycle < 0 {
			product = -product
		}
		a.small(product + partial)
		return
	}
	var tmp big.Int
	a.value.SetInt64(cycle)
	a.value.Mul(&a.value, tmp.SetInt64(turns))
	a.value.Add(&a.value, tmp.SetInt64(partial))
}

// Solve handles contiguous regular schedules and one-time order runs that
// jump directly into one of those schedules. Starts can be mid-ticket.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	data := make([]answer, len(queries))
	// A counter takes at most 60 tickets plus a leftover group of at
	// most seven. At six stages per ticket the furthest possible stage
	// of the same counter is 401 positions away in either direction.
	const reach = (60+7)*6 - 1
	const window = 2*reach + 1
	width := len(next)
	if width > window && len(queries) <= width/window {
		width = window
	}
	var runs []suffix
	active := -1
	for i, query := range queries {
		start, ticks := int(query[0]), query[1]
		out := &data[i]
		totals[i] = &out.value
		switch ticks {
		case 0:
			states[i] = start
			continue
		case 1:
			states[i] = next[start]
			out.small(cost[start])
			continue
		}

		origin := 0
		if width < len(next) {
			origin = min(max(0, start-reach), len(next)-width)
		}
		if active != origin {
			if runs == nil {
				runs = make([]suffix, width)
			}
			indexRuns(next, cost, runs, origin)
			active = origin
		}
		first := runs[start-origin]
		remaining := ticks - int64(first.end-start)
		if remaining < 0 {
			finish := start + int(ticks)
			states[i] = finish
			out.small(first.seconds - runs[finish-origin].seconds)
			continue
		}

		// The first jump lands inside a regular schedule. Its own jump
		// identifies the base, even when entry is in the middle.
		entry := next[first.end-1]
		regular := runs[entry-origin]
		base := next[regular.end-1]
		length := int64(regular.end - base)
		phase := remaining + int64(entry-base)
		turns := phase / length
		finish := base + int(phase%length)
		states[i] = finish
		partial := first.seconds + regular.seconds - runs[finish-origin].seconds
		out.total(turns, runs[base-origin].seconds, partial)
	}
	return states, totals
}
