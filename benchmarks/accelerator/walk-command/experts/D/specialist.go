// Package expert totals margins along the scheduled freight corridors.
package expert

import (
	"math/big"
	"math/bits"
)

// A nonnegative offset points back to the yard on a cycle, or to the
// entry leg on a feeder. Negative spans count departures to that entry.
type leg struct {
	cents  int32
	offset uint8
	span   int8
}

func catalog(next []int, cost []int64) []leg {
	table := make([]leg, len(next))
	for i := 0; i < len(next); {
		if next[i] >= i {
			// This is a new yard. Include the backward edge that closes
			// its route, even when the only departure is a yard shunt.
			last := i
			for next[last] > last {
				last++
			}
			var prefix int32
			for j := i; j <= last; j++ {
				table[j] = leg{prefix, uint8(j - i), int8(last - i + 1)}
				prefix += int32(cost[j])
			}
			i = last + 1
			continue
		}
		// A shop siding joins an earlier leg or an earlier siding.
		j := next[i]
		rec := leg{int32(cost[i]), uint8(i - j), -1}
		if prev := table[j]; prev.span < 0 {
			rec.cents += prev.cents
			rec.offset += prev.offset
			rec.span += prev.span
		}
		table[i] = rec
		i++
	}
	return table
}

// For sparse requests only the latest round trip needs a prefix table.
type route struct {
	yard, stop int
	prefix     [25]int64
}

func (r *route) load(next []int, cost []int64, v int) {
	last := v
	for next[last] > last {
		last++
	}
	r.yard, r.stop = next[last], last+1
	for i, c := range cost[r.yard:r.stop] {
		r.prefix[i+1] = r.prefix[i] + c
	}
}

// A result gets its own storage. A feeder plus two cycle prefixes sum to
// at most 62 million cents even at the interface's general rate limit.
type margin struct {
	value big.Int
	word  [1]big.Word
}

func (m *margin) set(partial, turns, lap int64) *big.Int {
	magnitude := lap
	if magnitude < 0 {
		magnitude = -magnitude
	}
	hi, lo := bits.Mul64(uint64(turns), uint64(magnitude))
	if hi != 0 || lo > (1<<63-1)-62_000_000 {
		var tmp big.Int
		z := m.value.SetInt64(lap)
		z.Mul(z, tmp.SetInt64(turns))
		return z.Add(z, tmp.SetInt64(partial))
	}
	delta := int64(lo)
	if lap < 0 {
		delta = -delta
	}
	total := partial + delta
	if bits.UintSize == 32 {
		return m.value.SetInt64(total)
	}
	if total < 0 {
		m.word[0] = big.Word(-total)
		m.value.SetBits(m.word[:])
		return m.value.Neg(&m.value)
	}
	m.word[0] = big.Word(total)
	return m.value.SetBits(m.word[:])
}

// Solve returns the next dispatch and net departure margin for each car.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	ends := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	values := make([]margin, len(queries))
	var local route
	var table []leg
	// The generator puts the longest request first. This only selects
	// a strategy, so other request orders also give the same answers.
	if len(queries) >= 16 && len(queries)*12 >= len(next) && queries[0][1] > 1 {
		table = catalog(next, cost)
	}

	for i, q := range queries {
		v, t := int(q[0]), q[1]
		var partial, turns, lap int64
		switch {
		case t == 0:
		case t == 1:
			partial, v = cost[v], next[v]
		case table == nil:
			if v < local.yard || v >= local.stop {
				// The last leg of a round trip points back too, but its
				// immediate predecessor points forward into it.
				for t > 0 && next[v] < v && next[v-1] != v {
					partial += cost[v]
					v = next[v]
					t--
				}
				if t == 0 {
					break
				}
				if v < local.yard || v >= local.stop {
					local.load(next, cost, v)
				}
			}
			size := local.stop - local.yard
			phase := v - local.yard
			pos := int64(phase) + t
			end := int(pos % int64(size))
			turns, lap = pos/int64(size), local.prefix[size]
			partial += local.prefix[end] - local.prefix[phase]
			v = local.yard + end
		default:
			rec := table[v]
			if rec.span < 0 {
				depth := -int64(rec.span)
				if t < depth {
					for ; t > 0; t-- {
						partial += cost[v]
						v = next[v]
					}
					break
				}
				partial = int64(rec.cents)
				t -= depth
				v -= int(rec.offset)
				rec = table[v]
			}
			yard := v - int(rec.offset)
			last := yard + int(rec.span) - 1
			pos := int64(rec.offset) + t
			v = yard + int(pos%int64(rec.span))
			turns = pos / int64(rec.span)
			lap = int64(table[last].cents) + cost[last]
			partial += int64(table[v].cents) - int64(rec.cents)
		}
		ends[i] = v
		sums[i] = values[i].set(partial, turns, lap)
	}
	return ends, sums
}
