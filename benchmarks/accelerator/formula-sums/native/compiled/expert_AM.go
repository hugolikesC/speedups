package main

import "math/big"

// expertAM counts whole rolls bought for dated shows, then subtracts sales.
// The first show leaves a gap smaller than one increment, so every later
// show needs at least one more roll. A further roll at level j >= 1 is
// needed when step*x > gap + j*m, with m usable tickets per roll.
func expertAM(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return big.NewInt(0)
	}
	roll, m, first := p["roll"], p["usable"], p["first"]
	base := (first + m - 1) / m
	if n == 1 {
		return big.NewInt(base*roll - first)
	}
	step := p["step"]
	sold := n*first + n*(n-1)*step/2
	rolls := n*base + (n - 1)
	gap := base*m - first

	// Level j contributes floor((top - j*m)/step) when positive.
	// Reversing the q levels gives floor((m*i + tail)/step), 0 <= i < q.
	// Sum the whole quotients and repeat on the smaller remainders.
	top := n*step - gap - 1
	for top >= m+step {
		if top < 2*m {
			rolls += (top - m) / step
			break
		}
		q := top / m
		tail := top - q*m
		slope, offset := m/step, tail/step
		rolls += q * ((q-1)*slope + 2*offset) / 2
		rest := m - slope*step
		if rest == 0 {
			break
		}
		top = q*rest + (tail - offset*step)
		m, step = step, rest
	}

	// At most 10^6 shows, fewer than 60,004,000 sales per show and
	// m >= 246 initially imply fewer than 2.5e14 blanks bought. The
	// decreasing top starts below 6e7. Since q*m <= top, the undivided
	// series product is bounded by top*top + 2*top, well within int64.
	return big.NewInt(rolls*roll - sold)
}
