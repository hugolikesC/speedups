package main

import "math/big"

// Sum (u + du*i) * (v + dv*i) over i from 0 through count-1.
// Here count <= 1200, starting values < 230000 and absolute steps <= 50.
// The sum of the absolute values of the three terms stays below 10^14.
func productsCO(count, u, du, v, dv int64) int64 {
	pairs := count * (count - 1)
	return count*u*v + (u*dv+v*du)*(pairs/2) + du*dv*(pairs*(2*count-1)/6)
}

// Unspent dollars follow r, r-b, r-2b, ... modulo a. The sequence repeats
// after a rows, so at most 45 iterations give the block and its prefix.
// The correction is below 1200 * 45 * 160000 since weight = 2*funds+a+2*base.
func unusedCO(count, r, a, b, weight int64) int64 {
	if b >= a {
		b -= a // The supplied rates satisfy 0 < b < 2*a.
	}
	if b == 0 {
		return count * r * (weight - r)
	}
	copies, tail := count/a, count%a
	var block, prefix int64
	for i := int64(1); i <= min(count, a); i++ {
		block += r * (weight - r)
		if i == tail {
			prefix = block
		}
		r -= b
		if r < 0 {
			r += a
		}
	}
	return copies*block + prefix
}

// For each rehearsal count y, the feasible soundcheck counts start at
// zero. With m choices their quotes sum to m*(2*base+2*b*y+a*(m-1))/2.
// Keep doubled totals until the end. At most 1600*1200 quotes have base
// <= 350, extra budget <= 79143 and time limit <= 2398 slots.
func expertCO(p map[string]int64) *big.Int {
	n, h := p["n"], p["h"]
	if n == 0 || h == 0 {
		return new(big.Int)
	}
	base, a, b := p["base"], p["sound"], p["room"]
	slots, funds := p["slots"], p["funds"]
	stop := min(h, slots/2+1, funds/b+1)
	if stop == 1 {
		last := min(n-1, slots, funds/a)
		return big.NewInt((last + 1) * (2*base + a*last) / 2)
	}

	// Count the initial rows in which all n choices fit.
	var y int64
	if slots >= n-1 && funds >= a*(n-1) {
		y = min(stop, (slots-n+1)/2+1, (funds-a*(n-1))/b+1)
	}
	twice := n * y * (2*base + a*(n-1) + b*(y-1))

	// At the time limit the extra cost drops by 2*a-b per row.
	// While that cost exceeds funds, the cash limit alone binds.
	drop := 2*a - b
	if gap := a*slots - drop*y - funds; y < stop && gap > 0 {
		count := min(stop-y, (gap+drop-1)/drop)
		u, v := funds+a-b*y, funds+2*base+b*y
		// For row y+i, a times its doubled total is
		// (u-b*i-r)*(v+b*i-r), where r is the unspent cash.
		// The cross terms involving both i and r cancel.
		whole := productsCO(count, u, -b, v, b)
		loss := unusedCO(count, (funds-b*y)%a, a, b, u+v)
		twice += (whole - loss) / a
		y += count
	}

	// When only time binds, each additional rehearsal removes two choices.
	if y < stop {
		m := slots - 2*y + 1
		price := 2*base + 2*b*y + a*(m-1)
		twice += productsCO(stop-y, m, -2, price, 2*(b-a))
	}
	return big.NewInt(twice / 2)
}
