package expert

import "math/big"

// Solve sums products of successive signed page size changes. The left
// destination and the right source must identify the same middle page.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	if len(left)*len(right) <= 64 {
		var sum int64
		for i := range left {
			a := &left[i]
			for j := range right {
				b := &right[j]
				if a[1] == b[0] {
					sum += (a[3] - a[2]) * (b[3] - b[2])
				}
			}
		}
		return big.NewInt(sum)
	}

	// Swap key positions together with their tables.
	build, probe := 1, 0
	if len(right) < len(left) {
		left, right = right, left
		build, probe = 0, 1
	}

	// Stop discovering the span as soon as an array would exceed twice
	// the row count. This decision affects storage only.
	first := left[0][build]
	lo, hi := first, first
	maxWidth := int64(2 * len(left))
	for i := 1; i < len(left); i++ {
		k := left[i][build]
		if k < lo {
			lo = k
		} else if k > hi {
			hi = k
		}
		if hi-lo >= maxWidth {
			break
		}
	}

	if lo == hi {
		var a, b int64
		for i := range left {
			a += left[i][3] - left[i][2]
		}
		if a == 0 {
			return new(big.Int)
		}
		for i := range right {
			if right[i][probe] == lo {
				b += right[i][3] - right[i][2]
			}
		}
		return new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
	}

	var dense []int64
	var sparse map[int64]int64
	if hi-lo < maxWidth {
		dense = make([]int64, hi-lo+1)
		for i := range left {
			row := &left[i]
			dense[row[build]-lo] += row[3] - row[2]
		}
	} else {
		sparse = make(map[int64]int64, len(left))
		for i := range left {
			row := &left[i]
			sparse[row[build]] += row[3] - row[2]
		}
	}

	// Each original pair contributes at most 4e12 in absolute value.
	// The block size bounds every partial sum even if all keys coincide.
	const pairs = (1<<63 - 1) / (2_000_000 * 2_000_000)
	block := pairs / len(left)
	var total, part big.Int
	for len(right) > 0 {
		n := block
		if n > len(right) {
			n = len(right)
		}
		batch := right[:n]
		var sum int64
		if dense != nil {
			for i := range batch {
				row := &batch[i]
				k := row[probe] - lo
				if k >= 0 && k < int64(len(dense)) {
					sum += dense[k] * (row[3] - row[2])
				}
			}
		} else {
			for i := range batch {
				row := &batch[i]
				if change := sparse[row[probe]]; change != 0 {
					sum += change * (row[3] - row[2])
				}
			}
		}
		right = right[n:]
		if len(right) == 0 && total.Sign() == 0 {
			return total.SetInt64(sum)
		}
		if sum != 0 {
			total.Add(&total, part.SetInt64(sum))
		}
	}
	return &total
}
