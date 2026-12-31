package expert

import (
	"math/big"
	"sort"
)

// Solve sums positive differences of the third fields, left minus right.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	if len(left)*len(right) <= 64 {
		var total int64
		for i := range left {
			for j := range right {
				if gap := left[i][2] - right[j][2]; gap > 0 {
					total += gap
				}
			}
		}
		return big.NewInt(total)
	}

	// Index the shorter input. Exchanging and negating both arguments
	// preserves every difference, including its sign.
	sign := int64(1)
	if len(left) < len(right) {
		left, right = right, left
		sign = -1
	}
	low := sign * right[0][2]
	high := low
	same := len(left) == len(right)
	for i := range right {
		key := sign * right[i][2]
		if key < low {
			low = key
		}
		if key > high {
			high = key
		}
		if same && right[i][2] != left[i][2] {
			same = false
		}
	}

	if low == high {
		var sum int64
		if !same {
			for i := range left {
				if delta := sign*left[i][2] - low; delta > 0 {
					sum += delta
				}
			}
		}
		return big.NewInt(sum * int64(len(right)))
	}
	width := int(high - low + 1)
	if width <= 128 || width <= 2*len(right) {
		return big.NewInt(histogram(left, right, sign, low, high, width, same))
	}
	return big.NewInt(ordered(left, right, sign, same))
}

func histogram(left, right []Row, sign, low, high int64, width int, same bool) int64 {
	var small [128]int64
	var bins []int64
	if width <= len(small) {
		bins = small[:width]
	} else {
		bins = make([]int64, width)
	}
	for i := range right {
		bins[sign*right[i][2]-low]++
	}
	n := int64(len(right))
	var count, total int64
	if same {
		// Crossing one unit boundary contributes one per separated pair.
		for _, frequency := range bins[:width-1] {
			count += frequency
			total += count * (n - count)
		}
		return total
	}

	// Reuse the frequency array for G(x) = sum of positive gaps at x.
	// G(x+1) - G(x) is the number of indexed keys at or below x.
	var gap int64
	for i, frequency := range bins {
		bins[i] = gap
		count += frequency
		gap += count
	}
	for i := range left {
		x := sign * left[i][2]
		if x > high {
			total += bins[width-1] + n*(x-high)
		} else if x > low {
			total += bins[x-low]
		}
	}
	return total
}

func ordered(left, right []Row, sign int64, same bool) int64 {
	keys := make([]int, len(right))
	for i := range right {
		keys[i] = int(sign * right[i][2])
	}
	sort.Ints(keys)
	var total int64
	if same {
		var before int64
		for i, key := range keys {
			total += int64(i)*int64(key) - before
			before += int64(key)
		}
		return total
	}

	prefix := make([]int64, len(keys)+1)
	for i, key := range keys {
		prefix[i+1] = prefix[i] + int64(key)
	}
	for i := range left {
		x := sign * left[i][2]
		k := sort.SearchInts(keys, int(x))
		total += int64(k)*x - prefix[k]
	}
	return total
}
