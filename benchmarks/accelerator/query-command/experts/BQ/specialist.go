package expert

import "math/big"

// Solve sums incoming counts from left times outgoing counts from right
// over all ordered pairs with equal directory keys.
func Solve(left, right []Row) *big.Int {
	answer := new(big.Int)
	if len(left) == 0 || len(right) == 0 {
		return answer
	}
	build, probe := left, right
	buildCol, probeCol := 3, 2
	if len(right) < len(left) {
		build, probe = right, left
		buildCol, probeCol = 2, 3
	}

	// Only nonzero weights need buckets. Both sums are bounded in
	// magnitude by 16384 * 1000000, even for duplicate keys.
	low, high := int64(1000001), int64(-1000001)
	var mass, total int64
	active := 0
	for i := range build {
		v := build[i][buildCol]
		if v == 0 {
			continue
		}
		active++
		total += v
		if v < 0 {
			mass -= v
		} else {
			mass += v
		}
		key := build[i][0]
		if key < low {
			low = key
		}
		if key > high {
			high = key
		}
	}
	if active == 0 {
		return answer
	}
	var part big.Int
	if low == high {
		if total == 0 {
			return answer
		}
		var other int64
		for i := range probe {
			if probe[i][0] == low {
				other += probe[i][probeCol]
			}
		}
		answer.SetInt64(total)
		return answer.Mul(answer, part.SetInt64(other))
	}

	span := int(high - low + 1)
	var local [32]int64
	var buckets []int64
	var sparse map[int64]int64
	if span <= len(local) || span <= 4*active {
		if span <= len(local) {
			buckets = local[:span]
		} else {
			buckets = make([]int64, span)
		}
		for i := range build {
			if v := build[i][buildCol]; v != 0 {
				buckets[build[i][0]-low] += v
			}
		}
	} else {
		sparse = make(map[int64]int64, active)
		for i := range build {
			if v := build[i][buildCol]; v != 0 {
				sparse[build[i][0]] += v
			}
		}
	}

	// Each contribution has magnitude at most mass * 1000000.
	// Bound the sum of absolute values within each int64 block.
	const budget int64 = (1<<63 - 1) / 1000000
	block := len(probe)
	if limit := budget / mass; limit < int64(block) {
		block = int(limit)
	}
	for len(probe) > 0 {
		if block > len(probe) {
			block = len(probe)
		}
		rows := probe[:block]
		var subtotal int64
		if buckets != nil {
			for i := range rows {
				index := rows[i][0] - low
				if index >= 0 && index < int64(span) {
					subtotal += buckets[index] * rows[i][probeCol]
				}
			}
		} else {
			for i := range rows {
				if v := rows[i][probeCol]; v != 0 {
					subtotal += sparse[rows[i][0]] * v
				}
			}
		}
		if subtotal != 0 {
			if answer.Sign() == 0 {
				answer.SetInt64(subtotal)
			} else {
				answer.Add(answer, part.SetInt64(subtotal))
			}
		}
		probe = probe[block:]
	}
	return answer
}
