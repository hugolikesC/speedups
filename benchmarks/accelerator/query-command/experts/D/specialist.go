package expert

import "math/big"

// Solve returns the target bytes for every document checking the full panel.
// The left table contains folders and the right table contains link lengths.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	// Even the largest absolute partial sum is below 2^34.
	var documents, targetBytes int64
	for i := range left {
		documents += left[i][1]
	}
	if documents == 0 {
		return new(big.Int)
	}
	for i := range right {
		targetBytes += right[i][3]
	}
	if targetBytes == 0 {
		return new(big.Int)
	}
	// Either small factor makes the absolute product strictly below 2^63.
	const limit int64 = 1 << 29
	if (-limit <= documents && documents <= limit) ||
		(-limit <= targetBytes && targetBytes <= limit) {
		return big.NewInt(documents * targetBytes)
	}
	return new(big.Int).Mul(big.NewInt(documents), big.NewInt(targetBytes))
}
