package main

import "math/big"

// solveD prices shipments whose carton counts increase by one each time.
func solveD(n int64, e []any) *big.Int {
	charge, fee := e[1].([]any), e[2].([]any)
	price := charge[2].([]any)
	start := num(charge, 1, 1)
	regular := num(price, 6)

	var total int64
	if count := min(n, -num(fee, 4)); count > 0 {
		total = count * num(fee, 5)
	}

	// At most 20,010,900,000 cartons and less than 4e13 cents.
	// Both threshold offsets are even, so signed division is exact.
	span := 2*start - 1
	volume := n * (n + span) / 2
	first := start - num(price, 4)/2
	if volume < first {
		return big.NewInt(total + regular*volume)
	}

	// A shipment reaching the target earns the new rate on every carton.
	// Find the largest k with k*(k+span)/2 <= target-1.
	before := func(target int64) int64 {
		k := (root(span*span+8*(target-1)) - span) / 2
		return k * (k + span) / 2
	}
	upper := price[5].([]any)
	reduced := num(upper, 6)
	total += (regular - reduced) * before(first)
	second := start - num(upper, 4)/2
	if volume < second {
		return big.NewInt(total + reduced*volume)
	}

	bulk := num(upper, 5)
	total += (reduced - bulk) * before(second)
	return big.NewInt(total + bulk*volume)
}
