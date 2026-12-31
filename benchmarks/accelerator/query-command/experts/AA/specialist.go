package expert

import "math/big"

// With matching strictly increasing IDs, every matching pair is positional.
func orderedTotal(pages, counts []Row) (int64, bool) {
	previous := int64(-1000001)
	var total int64
	for i := range pages {
		id := pages[i][0]
		if id <= previous || id != counts[i][0] {
			return 0, false
		}
		total += pages[i][3] * counts[i][3]
		previous = id
	}
	return total, true
}

// Solve sums page lines times incoming links over all matching document IDs.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	if len(left) == len(right) {
		if total, ok := orderedTotal(left, right); ok {
			return big.NewInt(total)
		}
	}

	// Both measures and both join keys occupy the same column positions.
	if len(left) > len(right) {
		left, right = right, left
	}
	low, high := left[0][0], left[0][0]
	for i := 1; i < len(left); i++ {
		id := left[i][0]
		if id < low {
			low = id
		} else if id > high {
			high = id
		}
	}

	if low == high {
		var a, b int64
		for i := range left {
			a += left[i][3]
		}
		if a == 0 {
			return new(big.Int)
		}
		for i := range right {
			if right[i][0] == low {
				b += right[i][3]
			}
		}
		return new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
	}

	span := int(high-low) + 1
	var dense []int64
	var sparse map[int64]int64
	if span <= 4*len(left) {
		dense = make([]int64, span)
		for i := range left {
			dense[left[i][0]-low] += left[i][3]
		}
	} else {
		sparse = make(map[int64]int64, len(left))
		for i := range left {
			sparse[left[i][0]] += left[i][3]
		}
	}

	// Each pair contributes at most 10^12 in magnitude. Keep the sum of
	// each batch within int64 even if every row matches the entire index.
	const safePairs = ((1 << 63) - 1) / (1000000 * 1000000)
	batchSize := safePairs / len(left)
	var result, part big.Int
	for len(right) != 0 {
		batch := right
		if len(batch) > batchSize {
			batch = batch[:batchSize]
		}
		var subtotal int64
		if dense != nil {
			for i := range batch {
				offset := int(batch[i][0] - low)
				if uint(offset) < uint(span) {
					subtotal += batch[i][3] * dense[offset]
				}
			}
		} else {
			for i := range batch {
				if v := batch[i][3]; v != 0 {
					subtotal += v * sparse[batch[i][0]]
				}
			}
		}
		if result.Sign() == 0 {
			result.SetInt64(subtotal)
		} else {
			result.Add(&result, part.SetInt64(subtotal))
		}
		right = right[len(batch):]
	}
	return &result
}
