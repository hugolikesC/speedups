package main

import "math/big"

// Every block of size sessions adds gain full crates at each offset.
// In the first block, at most gain (<= 3) additional crates fill up.
// Count each one from its first qualifying offset in every block.
//
// With n <= 1e6 and first <= 20, twice the kit count stays below
// 3.01e12. Twice the block correction is at most 3 * 250000 * 1e6.
// Even without a crate discount, 1550 cents per kit gives < 2.33e15.
func expertAS(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}
	first, gain, size := p["first"], p["gain"], p["size"]
	growth := (n - 1) * gain
	kits := n * (2*first + growth) / 2
	base := first / size
	crates := n * base
	gap := (base+1)*size - first
	if growth >= gap {
		blocks := n / size
		tail := n - blocks*size
		// Sum the block increases, using n+tail-size = size*(blocks-1)+2*tail.
		crates += gain * blocks * (n + tail - size) / 2
		for need := gap; need <= gain*(size-1); need += size {
			offset := (need + gain - 1) / gain
			crates += blocks*(size-offset) + max(tail-offset, 0)
		}
	}
	loose := kits - crates*size
	return big.NewInt(crates*p["crate"] + loose*p["single"])
}
