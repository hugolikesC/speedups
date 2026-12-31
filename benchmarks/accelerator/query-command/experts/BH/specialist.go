package expert

import (
	"math/big"
	"sort"
)

// Solve sums right line counts minus strictly smaller left line counts.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	var answer int64
	if len(left)*len(right) <= 64 {
		for i := range left {
			x := left[i][3]
			for j := range right {
				if y := right[j][3]; y > x {
					answer += y - x
				}
			}
		}
		return big.NewInt(answer)
	}

	// Index the shorter slice. Swapping and negating preserves y - x.
	sign := int64(1)
	if len(left) > len(right) {
		left, right = right, left
		sign = -1
	}
	n := int64(len(left))
	same := len(left) == len(right)
	lo := sign * left[0][3]
	hi := lo
	var sum int64
	for i := range left {
		x := sign * left[i][3]
		if x < lo {
			lo = x
		}
		if x > hi {
			hi = x
		}
		sum += x
		if same && x != right[i][3] {
			same = false
		}
	}
	if lo == hi {
		if same {
			return new(big.Int)
		}
		for i := range right {
			if y := sign * right[i][3]; y > lo {
				answer += y - lo
			}
		}
		return big.NewInt(n * answer)
	}

	if hi-lo < 4*n {
		// Before visiting bucket v, gap is the total at threshold v.
		// Raising the threshold by one adds one for every x <= v.
		bins := make([]int64, hi-lo+1)
		for i := range left {
			bins[sign*left[i][3]-lo]++
		}
		var count, gap int64
		if same {
			for _, frequency := range bins {
				answer += frequency * gap
				count += frequency
				gap += count
			}
			return big.NewInt(answer)
		}
		for i, frequency := range bins {
			bins[i] = gap
			count += frequency
			gap += count
		}
		for i := range right {
			y := sign * right[i][3]
			if y >= hi {
				answer += n*y - sum
			} else if y > lo {
				answer += bins[y-lo]
			}
		}
		return big.NewInt(answer)
	}

	// Every signed line count fits even a 32-bit int. Promote before doing
	// arithmetic on the sorted values.
	ordered := make([]int, len(left))
	for i := range left {
		ordered[i] = int(sign * left[i][3])
	}
	sort.Ints(ordered)
	if same {
		// Position i occurs positively i times and negatively n-1-i times.
		for i, x := range ordered {
			answer += (2*int64(i) + 1 - n) * int64(x)
		}
		return big.NewInt(answer)
	}

	prefix := make([]int64, len(ordered)+1)
	for i, x := range ordered {
		prefix[i+1] = prefix[i] + int64(x)
	}
	for i := range right {
		y := sign * right[i][3]
		if y >= hi {
			answer += n*y - sum
		} else if y > lo {
			k := sort.SearchInts(ordered, int(y))
			answer += int64(k)*y - prefix[k]
		}
	}
	return big.NewInt(answer)
}
