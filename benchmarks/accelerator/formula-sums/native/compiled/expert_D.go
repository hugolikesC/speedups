package main

import "math/big"

// Each regular crew-hour costs two half-hours of base pay and each
// overtime hour costs three. Since 0 <= regular <= n, the paid units
// total 2*regular + 3*(n-regular) and never exceed 3,000,000.
// The crew costs at most 6*1,400 + 2,100 = 10,500 cents per half-hour,
// so the product is at most 31,500,000,000 cents and fits in int64.
func expertD(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}
	units := 3*n - p["regular"]
	crew := p["lead"] + p["aides"]*p["wage"]
	return big.NewInt(units * crew)
}
