package expert

import (
	"math/big"
	"math/bits"
)

// A run ends at the first nonconsecutive successor. Its last edge
// goes back from the exclusive end by rewind photographs.
type suffix struct {
	hold   int32
	length uint16
	rewind uint16
}

// Sparse batches fill only missing suffixes. Stop at an existing suffix
// or at a run boundary, then fill the gap from right to left.
func fill(next []int, cost []int64, table []suffix, x int) suffix {
	i := x
	var s suffix
	for {
		if table[i].length != 0 {
			s = table[i]
			break
		}
		if next[i] != i+1 {
			s.rewind = uint16(i + 1 - next[i])
			i++
			break
		}
		i++
	}
	for i > x {
		i--
		s.hold += int32(cost[i])
		s.length++
		table[i] = s
	}
	return s
}

// Dense batches benefit from one sequential pass over all the albums.
func prepare(next []int, cost []int64, table []suffix) {
	var s suffix
	for i := len(next) - 1; i >= 0; i-- {
		if next[i] != i+1 {
			s = suffix{rewind: uint16(i + 1 - next[i])}
		}
		s.hold += int32(cost[i])
		s.length++
		table[i] = s
	}
}

// Return the final photograph, partial holds, lap count and one lap's hold.
func seek(next []int, cost []int64, table []suffix, x int, t int64) (int, int64, int64, int64) {
	s := table[x]
	if s.length == 0 {
		s = fill(next, cost, table, x)
	}
	var partial int64
	for {
		if t < int64(s.length) {
			dest := x + int(t)
			return dest, partial + int64(s.hold-table[dest].hold), 0, 0
		}
		partial += int64(s.hold)
		t -= int64(s.length)
		end := x + int(s.length)
		x = end - int(s.rewind)
		if t == 0 {
			return x, partial, 0, 0
		}

		s = table[x]
		if s.length == 0 {
			s = fill(next, cost, table, x)
		}
		// A rewind into this same run lands exactly on the reel cover.
		// The only other rewinds go from preview to story or story to reel.
		if x+int(s.length) == end {
			laps := t / int64(s.length)
			dest := x + int(t-laps*int64(s.length))
			partial += int64(s.hold - table[dest].hold)
			return dest, partial, laps, int64(s.hold)
		}
	}
}

type reply struct {
	value big.Int
	words [64 / bits.UintSize]big.Word
}

// Published holds are positive and at most 9500 ms. Even the longest
// request fits uint64. Handle other signed costs on the same graph too.
func (r *reply) finish(partial, laps, lap int64) *big.Int {
	if partial >= 0 && lap >= 0 {
		hi, lo := bits.Mul64(uint64(laps), uint64(lap))
		result, carry := bits.Add64(lo, uint64(partial), 0)
		if hi|carry == 0 {
			r.words[0] = big.Word(result)
			if bits.UintSize == 32 {
				r.words[len(r.words)-1] = big.Word(result >> 32)
			}
			return r.value.SetBits(r.words[:])
		}
	}
	r.value.SetInt64(partial)
	if laps != 0 && lap != 0 {
		var count, extra big.Int
		count.SetInt64(laps)
		extra.SetInt64(lap)
		r.value.Add(&r.value, extra.Mul(&extra, &count))
	}
	return &r.value
}

// Solve answers independent playback requests in their original order.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	photos := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	replies := make([]reply, len(queries))
	var table []suffix
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		switch {
		case t == 0:
			photos[i], totals[i] = x, &replies[i].value
		case t == 1:
			photos[i], totals[i] = next[x], replies[i].finish(cost[x], 0, 0)
		case next[x] == x:
			photos[i], totals[i] = x, replies[i].finish(0, t, cost[x])
		case t == 2:
			y := next[x]
			photos[i], totals[i] = next[y], replies[i].finish(cost[x]+cost[y], 0, 0)
		default:
			if table == nil {
				table = make([]suffix, len(next))
				// A full album starts at 24 photos. This choice affects
				// preprocessing only. Both paths produce identical entries.
				if len(queries)*24 >= len(next) {
					prepare(next, cost, table)
				}
			}
			dest, partial, laps, lap := seek(next, cost, table, x, t)
			photos[i], totals[i] = dest, replies[i].finish(partial, laps, lap)
		}
	}
	return photos, totals
}
