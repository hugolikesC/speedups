package expert

import "math/big"

// Solve returns the signed bytes saved by sending the link index once
// per directory. The left table holds folders and the right holds pages.
func Solve(left, right []Row) *big.Int {
	answer := new(big.Int)
	if len(left) == 0 || len(right) == 0 {
		return answer
	}

	copies := -int64(len(left))
	for i := range left {
		copies += left[i][1]
	}
	if copies == 0 {
		return answer
	}

	words := 3 * int64(len(right))
	for i := range right {
		words += right[i][2] + right[i][3]
	}
	size := 4 * words

	// The input bounds give |copies| < 2^34 and |size| < 2^37.
	// Either guard alone makes the product strictly smaller than 2^63
	// in magnitude, so the common path needs only the output integer.
	if (-1<<26 <= copies && copies <= 1<<26) || (-1<<29 <= size && size <= 1<<29) {
		return answer.SetInt64(copies * size)
	}
	var a, b big.Int
	return answer.Mul(a.SetInt64(copies), b.SetInt64(size))
}
