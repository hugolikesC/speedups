package main

import "math/big"

// Fix wide count y. Each additional narrow rack adds d slots. For
// z = 2*t+d-1 and F(t) = z*(z*z-d*d-3), F(t)-F(t-d) = 24*d*t*(t-1).
// Thus two endpoints give the scaled sum for any interval of narrow counts.
// Sum F along an arithmetic progression by pairing terms about its center.
// Odd centered powers cancel, and 3 times the variance is step²*(n²-1).
func shapeCR(step, n, d int64) (int64, int64) {
	return d - 1 + (n-1)*step, step*step*(n*n-1) - d*d - 3
}

func runCR(t, step, n, d int64) int64 {
	offset, adjust := shapeCR(step, n, d)
	center := 2*t + offset
	return n * center * (center*center + adjust)
}

// The last narrow count here is (budget - cost*y) / unit, rounded down.
// Compute a single cycle of endpoints by carrying the unused budget.
// All later cycles translate those endpoints by the same number of slots.
func edgeCR(lo, hi, budget, unit, cost, sn, sw int64) int64 {
	if lo > hi {
		return 0
	}
	free := budget - cost*lo
	x := free / unit
	t := sn*x + sw*lo
	rows := hi - lo + 1
	if rows == 1 {
		return runCR(t, 0, 1, sn)
	}

	q := cost / unit
	spill := cost - q*unit
	gain := sw - sn*q
	if spill == 0 {
		return runCR(t, gain, rows, sn)
	}
	g, r := unit, spill
	for r != 0 {
		g, r = r, g%r
	}
	period := unit / g
	step := (unit*sw - cost*sn) / g
	copies := rows / period
	extra := rows - copies*period
	left := free - x*unit
	// The first extra residues have one more row. Share the cubic
	// coefficients for each length. At most 32 area residues and
	// 5 stock residues are needed for the available rack models.
	limit := min(period, rows)
	var sum, i int64
	for i < limit {
		count, stop := copies, limit
		if i < extra {
			count++
			stop = extra
		}
		offset, adjust := shapeCR(step, count, sn)
		var group int64
		for ; i < stop; i++ {
			z := 2*t + offset
			group += z * (z*z + adjust)
			t += gain
			left -= spill
			if left < 0 {
				left += unit
				t -= sn
			}
		}
		sum += count * group
	}
	return sum
}

func expertCR(p map[string]int64) *big.Int {
	n, h := p["n"], p["h"]
	if n == 0 || h == 0 {
		return new(big.Int)
	}
	sn, sw := p["sn"], p["sw"]
	an, aw := p["an"], p["aw"]
	area, stock := p["floor"], p["stock"]

	// The real lower bound (stock-sw*y)/sn must fit below the real
	// area bound (area-aw*y)/an. This gives slope*y <= margin.
	// Also intersect the allowed narrow counts with [1,n].
	// When no integer lies inside, the two endpoint values cancel.
	lo := max(int64(1), (stock-sn*n+sw-1)/sw)
	hi := min(h, (area-an)/aw)
	slope := sn*aw - an*sw
	margin := sn*area - an*stock
	if slope > 0 {
		hi = min(hi, margin/slope)
	} else if slope < 0 {
		lo = max(lo, (-margin-slope-1)/(-slope))
	} else if margin < 0 {
		return new(big.Int)
	}
	if lo > hi {
		return new(big.Int)
	}

	// Above the area cutoff fewer than n narrow racks fit. Below the
	// stock requirement subtract capacities up to stock-1. Splits below
	// y=1 clamp to lo-1, so truncation of negative quotients is harmless.
	full := max(lo-1, min(hi, (area-an*n)/aw))
	reject := max(lo-1, min(hi, (stock-1-sn)/sw))
	upper := runCR(sn*n+sw*lo, sw, full-lo+1, sn)
	upper += edgeCR(full+1, hi, area, an, aw, sn, sw)
	lower := edgeCR(lo, reject, stock-1, sn, sw, sn, sw)
	lower += runCR(sw*(reject+1), sw, hi-reject, sn)

	// At most 1200 rows have t <= 1600*10 + 1200*20 = 40000.
	// Hence |center| < 81000 and step²*(count²-1) <= 3*40000²
	// from the endpoint span. Each scaled sum is below 1.2e18.
	return big.NewInt((upper - lower) / (24 * sn))
}
