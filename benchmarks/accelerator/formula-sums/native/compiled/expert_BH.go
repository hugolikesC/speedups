package main

import "math/big"

// Advancing by size days adds growth full crates to the daily rental.
// Split the horizon into blocks of this length and a partial final block.
// Inside one block, count days past each capacity threshold (at most five).
func expertBH(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}
	first, growth, size := p["first"], p["growth"], p["size"]
	punnets := n * (2*first + (n-1)*growth) / 2
	base := (first + size - 1) / size
	blocks, tail := n/size, n%size

	// Sum the daily block indices from zero. With n = blocks*size + tail,
	// size*blocks*(blocks-1)/2 + tail*blocks = blocks*(n+tail-size)/2.
	crates := n*base + growth*blocks*(n+tail-size)/2
	lastExtra := growth * (min(size, n) - 1)
	for space := base*size - first; space < lastExtra; space += size {
		// Exactly filling a crate does not trigger another rental.
		day := space/growth + 1
		crates += blocks*(size-day) + max(tail-day, 0)
	}

	// Before division both series products are below 5.1e12. Each of at
	// most 1e6 days uses under 5.1e6 punnets and 640000 crates, so rates
	// of at most 4 and 90 cents keep the result below 8e13 cents.
	return big.NewInt(punnets*p["fee"] + crates*p["rent"])
}
