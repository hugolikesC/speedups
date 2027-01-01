package main

import "math/big"

type hallBW struct {
	a, d, gap int64 // front seats, extra seats per rear section, stage gap
}

// For s total sections with r at the rear, seat-metres are
// a*s*(s+gap) + d*r*(2*s+gap-r). Summing over r=1..m gives a cubic.
// Along (s,m) advancing by (u,v), average this cubic about the midpoint.
// Odd powers vanish and the mean squared index offset is (count²-1)/12.
func (z hallBW) runBW(s, m, count, u, v int64) int64 {
	if count <= 0 {
		return 0
	}
	S := 2*s + (count-1)*u // doubled midpoint coordinates
	M := 2*m + (count-1)*v
	g := S + z.gap
	center := M * (3*z.a*S*(S+2*z.gap) + z.d*(M+2)*(3*g-M-1))
	if count == 1 {
		return center
	}
	bend := z.a*(M*u*u+2*g*u*v) + z.d*((g-M-1)*v*v+2*(M+1)*u*v)
	return count * (center + (count*count-1)*bend) // scaled by 24
}

// At a seat limit, m=floor((limit-a*s)/d). Stepping by d/gcd(a,d)
// keeps its remainder constant, so each of at most nine classes is linear.
func (z hallBW) budgetBW(lo, hi, limit, u, v int64) int64 {
	var sum int64
	for s := lo; s <= hi && s < lo+u; s++ {
		sum += z.runBW(s, (limit-z.a*s)/z.d, (hi-s)/u+1, u, v)
	}
	return sum
}

func expertBW(p map[string]int64) *big.Int {
	n, h := p["n"], p["h"]
	if n == 0 || h == 0 {
		return new(big.Int)
	}
	a, b, gap := p["small"], p["large"], p["gap"]
	d := b - a
	z := hallBW{a, d, gap}
	sold, cap := p["sold"], p["cap"]
	depth := (p["depth"] - gap) / 2

	// Rear counts range from max(1,s-n) to min(h,s-1). Intersect the
	// resulting seat range with [sold,cap] before summing any prefixes.
	// A negative division for a lower bound is dominated by s >= 2.
	lo := max(2, (sold+d+b-1)/b, (sold-d*h+a-1)/a)
	hi := min(n+h, depth, (cap-d)/a, (cap+d*n)/b)
	if lo > hi {
		return new(big.Int)
	}
	g, r := a, d
	for r != 0 {
		g, r = r, g%r
	}
	u, v := d/g, -a/g

	// Until full, every possible rear count fits the seat cap.
	// Its maximum grows as s-1, then stays at h.
	full := min(hi, max((cap+d)/b, (cap-d*h)/a))
	stop := min(full, h+1)
	sum := z.runBW(lo, lo-1, stop-lo+1, 1, 1)
	start := max(lo, h+2)
	sum += z.runBW(start, h, full-start+1, 1, 0)
	sum += z.budgetBW(max(lo, full+1), hi, cap, u, v)

	// Remove counts below sold. Once the smallest layout meets sold,
	// only the fictitious counts below s-n remain to be removed.
	short := min(hi, (sold-1-d)/a, (sold-1+d*n)/b)
	sum -= z.budgetBW(lo, short, sold-1, u, v)
	start = max(lo, short+1, n+2)
	sum -= z.runBW(start, start-n-1, hi-start+1, 1, 1)

	// S<=5600, M<=2400, u<=9, |v|<=8, a<=16, d<=18, gap<=4.
	// Thus |center|<6e12, |bend|<32e6, count<=2800. The two sets
	// of prefixes cover at most 5600 indices in all, bounding even
	// the sum of absolute scaled run totals by 1.5e18.
	return big.NewInt(sum / 24)
}
