package main

import "math/big"

// After size weeks the partial rack repeats and the full rack count
// increases by add. For b complete blocks and a tail, this shift contributes
// add * (size*b*(b-1)/2 + b*tail) racks across the schedule.
//
// With n <= 1e6, start <= 95 and add <= 5, twice the bin total is below
// 5.001e12. Since size >= 8, b <= 125000 and twice the shift is below
// 6.26e11. Each bin costs at most 600 cents and earns at most 60 cents
// credit, so both cost terms stay below 1.501e15 cents and fit in int64.
func expertBD(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}
	start, add, size := p["start"], p["add"], p["size"]
	bins := n * (2*start + (n-1)*add) / 2
	blocks, tail := n/size, n%size
	base, spare := start/size, start%size
	racks := n*base + add*blocks*(n+tail-size)/2

	// Within a block, each additional full rack earns credit from its
	// first threshold crossing onward. There are at most add crossings.
	last := spare + (min(n, size)-1)*add
	for target := size; target <= last; target += size {
		first := (target - spare + add - 1) / add
		racks += blocks*(size-first) + max(tail-first, 0)
	}
	return big.NewInt(p["unit"]*bins - p["credit"]*racks)
}
