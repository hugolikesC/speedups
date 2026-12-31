package expert

import "math/big"

// Solve sums destination line counts times inbound counts over all matching
// physical rows. The left key is traffic[1] and the right key is pages[0].
func Solve(left, right []Row) *big.Int {
	answer := new(big.Int)
	if len(left) == 0 || len(right) == 0 {
		return answer
	}
	build, scan := left, right
	key, other := 1, 0
	if len(right) < len(left) {
		build, scan = right, left
		key, other = 0, 1
	}

	// Stop probing the span as soon as a compact array is ruled out.
	lo, hi := build[0][key], build[0][key]
	limit := int64(3 * len(build))
	var weight int64
	for i := range build {
		id := build[i][key]
		if id < lo {
			lo = id
		}
		if id > hi {
			hi = id
		}
		if hi-lo >= limit {
			break
		}
		weight += build[i][3]
	}

	var part big.Int
	if lo == hi {
		if weight == 0 {
			return answer
		}
		var subtotal int64
		for i := range scan {
			if scan[i][other] == lo {
				subtotal += scan[i][3]
			}
		}
		if len(build) == 1 {
			return answer.SetInt64(weight * subtotal)
		}
		answer.SetInt64(weight)
		return answer.Mul(answer, part.SetInt64(subtotal))
	}

	var dense []int64
	var sparse map[int64]int64
	if hi-lo < limit {
		dense = make([]int64, hi-lo+1)
		for i := range build {
			dense[build[i][key]-lo] += build[i][3]
		}
	} else {
		sparse = make(map[int64]int64, len(build))
		for i := range build {
			if v := build[i][3]; v != 0 {
				sparse[build[i][key]] += v
			}
		}
		if len(sparse) == 0 {
			return answer
		}
	}

	// Each pair contributes at most 10^12 in magnitude. Even if every
	// row matches, no signed subtotal covers more than 9,223,372 pairs.
	const safePairs = 9_223_372
	block := safePairs / len(build)
	for len(scan) != 0 {
		size := block
		if size > len(scan) {
			size = len(scan)
		}
		var subtotal int64
		if dense != nil {
			for i := range scan[:size] {
				offset := scan[i][other] - lo
				if offset >= 0 && offset < int64(len(dense)) {
					subtotal += dense[offset] * scan[i][3]
				}
			}
		} else {
			for i := range scan[:size] {
				subtotal += sparse[scan[i][other]] * scan[i][3]
			}
		}
		scan = scan[size:]
		if len(scan) == 0 && answer.Sign() == 0 {
			return answer.SetInt64(subtotal)
		}
		if subtotal != 0 {
			answer.Add(answer, part.SetInt64(subtotal))
		}
	}
	return answer
}
