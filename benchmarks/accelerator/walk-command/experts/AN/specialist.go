package expert

import (
	"math/big"
	"math/bits"
)

// Each scene has at most 48 groups of 11 positions. Even at the full
// input cost bound, a suffix in one scene fits in a signed 32-bit word.
const maxSceneAN = 48 * 11

type cueAN struct {
	tail int32 // inclusive cost through the last cue of this run
	pos  int16 // ring offset, or remaining strip length
	span int16 // signed ring size, zero for a strip
}

// A ring detent is known. Walk to an extreme of the physical interval,
// then sum from the last played cue back towards the first played cue.
func ringAN(index []cueAN, next []int, cost []int64, d int) {
	var tail int32
	if next[d] > d+1 || next[d] == d-1 {
		low := d
		for next[low] == low-1 {
			low--
		}
		high := next[low]
		span := -int16(high - low + 1)
		for i := low; i <= high; i++ {
			tail += int32(cost[i])
			index[i] = cueAN{tail, int16(high - i), span}
		}
		return
	}
	high := d
	for next[high] == high+1 {
		high++
	}
	low := next[high]
	span := int16(high - low + 1)
	for i := high; i >= low; i-- {
		tail += int32(cost[i])
		index[i] = cueAN{tail, int16(i - low), span}
	}
}

// The first link that does not advance by one necessarily lands on a
// ring. After indexing that ring, any still unknown x belongs to a strip.
func discoverAN(index []cueAN, next []int, cost []int64, x int) {
	last := x
	for next[last] == last+1 {
		last++
	}
	d := next[last]
	if index[d].span == 0 {
		ringAN(index, next, cost, d)
	}
	if index[x].span != 0 {
		return
	}
	first := x
	for first > 0 && next[first-1] == first {
		first--
	}
	var tail int32
	for i := last; i >= first; i-- {
		tail += int32(cost[i])
		index[i] = cueAN{tail, int16(last - i + 1), 0}
	}
}

// Return the destination and a decomposition into base + turns*rate.
func travelAN(index []cueAN, next []int, cost []int64, x int, ticks int64) (int, int64, int64, int64) {
	c := index[x]
	var base int64
	if c.span == 0 {
		if c.pos == 0 {
			discoverAN(index, next, cost, x)
			c = index[x]
		}
		if c.span == 0 {
			if ticks < int64(c.pos) {
				end := x + int(ticks)
				return end, int64(c.tail - index[end].tail), 0, 0
			}
			base = int64(c.tail)
			ticks -= int64(c.pos)
			x = next[x+int(c.pos)-1]
			c = index[x]
		}
	}

	stride, size := 1, int64(c.span)
	if size < 0 {
		stride, size = -1, -size
	}
	first := x - stride*int(c.pos)
	distance := int64(c.pos) + ticks
	turns := distance / size
	end := first + stride*int(distance-turns*size)
	base += int64(c.tail - index[end].tail)
	return end, base, turns, int64(index[first].tail)
}

// The normal lighting range needs one signed 64-bit result. Give each
// integer separate backing words in a single allocation for the batch.
type amountAN struct {
	value big.Int
	words [64 / bits.UintSize]big.Word
}

func (a *amountAN) store(base, turns, rate int64) {
	const limit = 1<<63 - 1 - 2*maxSceneAN*1_000_000
	const safeRate = limit / 1_000_000_000_000_000
	const safeTurns = limit / (maxSceneAN * 1_000_000)
	a.value.SetBits(a.words[:])
	if (rate >= -safeRate && rate <= safeRate) || turns <= safeTurns {
		a.value.SetInt64(base + turns*rate)
		return
	}
	// Also accept the broader departure-cost range on the same layout.
	var part big.Int
	a.value.SetInt64(turns)
	a.value.Mul(&a.value, part.SetInt64(rate))
	a.value.Add(&a.value, part.SetInt64(base))
}

// Solve answers rehearsal requests on contiguous rings with linear entries.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	ends := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	amounts := make([]amountAN, len(queries))
	var index []cueAN
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		a := &amounts[i]
		sums[i] = &a.value
		switch {
		case t == 0:
			ends[i] = x
		case t == 1:
			ends[i] = next[x]
			a.store(cost[x], 0, 0)
		case next[x] == x:
			ends[i] = x
			a.store(0, t, cost[x])
		case t == 2:
			ends[i] = next[next[x]]
			a.store(cost[x]+cost[next[x]], 0, 0)
		default:
			if index == nil {
				index = make([]cueAN, len(next))
			}
			end, base, turns, rate := travelAN(index, next, cost, x, t)
			ends[i] = end
			a.store(base, turns, rate)
		}
	}
	return ends, sums
}
