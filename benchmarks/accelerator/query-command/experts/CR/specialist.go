package expert

import "math/big"

// Each term is bounded in magnitude by 10^12. Even if every pair
// matches, this many pair contributions fit in one signed partial sum.
const pairLimit = (1<<63 - 1) / (1000000 * 1000000)

// Solve sums left[3] * right[3] for ordered pairs with equal field zero.
func Solve(left, right []Row) *big.Int {
	answer := new(big.Int)
	if len(left) == 0 || len(right) == 0 {
		return answer
	}
	// Choose an index side without changing either input. Each ordered
	// pair still contributes once because multiplication is commutative.
	indexed, probes := left, right
	if len(left) > len(right) {
		indexed, probes = right, left
	}
	lo, hi := indexed[0][0], indexed[0][0]
	for i := 1; i < len(indexed); i++ {
		k := indexed[i][0]
		if k < lo {
			lo = k
		} else if k > hi {
			hi = k
		}
	}
	if lo == hi {
		var a, b int64
		for i := range indexed {
			a += indexed[i][3]
		}
		for i := range probes {
			if probes[i][0] == lo {
				b += probes[i][3]
			}
		}
		var factor big.Int
		answer.SetInt64(a)
		return answer.Mul(answer, factor.SetInt64(b))
	}

	// Use direct addressing only when the range is small or comparable
	// to the number of rows. A directory total is at most 16384 * 10^6
	// in magnitude, including when the same row occurs multiple times.
	var small [64]int64
	var dense []int64
	var sparse map[int64]int64
	width := int(hi-lo) + 1
	if width <= len(small) {
		dense = small[:width]
	} else if width <= 2*len(indexed) {
		dense = make([]int64, width)
	}
	if dense != nil {
		for i := range indexed {
			dense[indexed[i][0]-lo] += indexed[i][3]
		}
	} else {
		sparse = make(map[int64]int64, len(indexed))
		for i := range indexed {
			sparse[indexed[i][0]] += indexed[i][3]
		}
	}

	// Each block represents at most pairLimit original ordered pairs.
	// Accumulate across blocks with arbitrary precision, including when
	// a large positive prefix could later be cancelled by a negative one.
	step := pairLimit / len(indexed)
	var part big.Int
	for start := 0; start < len(probes); start += step {
		end := start + step
		if end > len(probes) {
			end = len(probes)
		}
		rows := probes[start:end]
		var sum int64
		if dense != nil {
			for i := range rows {
				j := int(rows[i][0] - lo)
				if j >= 0 && j < len(dense) {
					sum += rows[i][3] * dense[j]
				}
			}
		} else {
			for i := range rows {
				sum += rows[i][3] * sparse[rows[i][0]]
			}
		}
		if start == 0 {
			answer.SetInt64(sum)
		} else {
			answer.Add(answer, part.SetInt64(sum))
		}
	}
	return answer
}
