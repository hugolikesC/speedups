// Package expert sums squared size differences within matching directories.
package expert

import "math/big"

type moments struct {
	count, sum, squares int64
}

// gaps adds up (x - y)^2 over the sizes y represented by m.
func (m *moments) gaps(x int64) int64 {
	return (m.count*x-2*m.sum)*x + m.squares
}

type accumulator struct {
	pending int64
	blocks  big.Int
}

// Each contribution is nonnegative and below 2^57, even after doubling
// for a self join. The previous pending value is always below 2^62.
func (a *accumulator) add(value int64) {
	a.pending += value
	if a.pending >= 1<<62 {
		a.blocks.Add(&a.blocks, big.NewInt(a.pending))
		a.pending = 0
	}
}

func (a *accumulator) result() *big.Int {
	if a.blocks.Sign() == 0 {
		return a.blocks.SetInt64(a.pending)
	}
	return a.blocks.Add(&a.blocks, big.NewInt(a.pending))
}

// Solve pairs left (pages) with right (pages2) on directory field 1.
// Every ordered pair contributes the squared difference of field 2.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	if len(left)*len(right) <= 64 {
		var sum int64
		for i := range left {
			for j := range right {
				if left[i][1] == right[j][1] {
					d := left[i][2] - right[j][2]
					sum += d * d
				}
			}
		}
		return big.NewInt(sum)
	}

	// Both the filter and squared difference are symmetric.
	indexed, probes := left, right
	if len(indexed) > len(probes) {
		indexed, probes = right, left
	}
	same := len(indexed) == len(probes)
	lo, hi := indexed[0][1], indexed[0][1]
	for i := range indexed {
		key := indexed[i][1]
		if key < lo {
			lo = key
		} else if key > hi {
			hi = key
		}
		if same && (key != probes[i][1] || indexed[i][2] != probes[i][2]) {
			same = false
		}
	}

	// Dense ranges need only an offset. For sparse ranges, give each
	// distinct key a positive slot, leaving slot zero empty for misses.
	width := int(hi - lo + 1)
	var slots map[int64]int
	if width > 2*len(indexed) {
		width = len(indexed) + 1
		slots = make(map[int64]int, len(indexed))
	}
	groups := make([]moments, width)
	var answer accumulator
	for i := range indexed {
		key, x := indexed[i][1], indexed[i][2]
		slot := int(key - lo)
		if slots != nil {
			slot = slots[key]
			if slot == 0 {
				slot = len(slots) + 1
				slots[key] = slot
			}
		}
		m := &groups[slot]
		if same && m.count != 0 {
			// The diagonal contributes zero. Pair x with each earlier
			// row in its directory once and count both orientations.
			answer.add(2 * m.gaps(x))
		}
		m.count++
		m.sum += x
		m.squares += x * x
	}

	if !same {
		for i := range probes {
			key := probes[i][1]
			slot := int(key - lo)
			if slots != nil {
				slot = slots[key]
			} else if uint(slot) >= uint(len(groups)) {
				// The unsigned comparison also rejects keys below lo.
				continue
			}
			m := &groups[slot]
			if m.count != 0 {
				answer.add(m.gaps(probes[i][2]))
			}
		}
	}
	return answer.result()
}
