package main

import "math/big"

// Sum (k - fall*i)*(v + rise*i) for 0 <= i < count.
// Here count <= 1200, k <= 1600, v <= 45626, fall <= 15 and rise <= 90.
// Even using those maxima together, the absolute terms total < 2e12
// per progression. At most nine progressions contribute.
func blendStripCJ(count, k, fall, v, rise int64) int64 {
	linear := count * (count - 1) / 2
	square := linear * (2*count - 1) / 3
	return count*k*v + linear*(k*rise-fall*v) - square*fall*rise
}

func expertCJ(p map[string]int64) *big.Int {
	n, h := p["n"], p["h"]
	if n == 0 || h == 0 {
		return big.NewInt(0)
	}
	a, b, pouch := p["oats"], p["hearts"], p["pouch"]
	low, high, budget := p["low"], p["high"], p["budget"]

	// At j hearts, both lower oat bounds 1 and low-j must fit the
	// stock, fill and budget caps. Since b > a these give one interval.
	// Negative quotients truncate to <= 0, harmless since j starts at 1.
	j := max(int64(1), low-n)
	end := min(h, high-1, (budget-a)/b, (budget-a*low)/(b-a))
	if j > end {
		return big.NewInt(0)
	}
	if j == end {
		left := max(int64(1), low-j)
		right := min(n, high-j, (budget-b*j)/a)
		return big.NewInt((right - left + 1) * (2*(pouch+b*j) + a*(left+right)) / 2)
	}

	// Twice the price of oats 1..k is k*(base + 2*b*j + a*k).
	// Subtract the prefix ending at low-j-1 wherever it is positive.
	base := 2*pouch + a
	var twice int64
	if last := min(end, low-2); last >= j {
		k := low - 1 - j
		twice -= blendStripCJ(last-j+1, k, 1, base+2*b*j+a*k, 2*b-a)
	}

	// The maximum oat count is the minimum of the stock, fill and
	// budget caps. Their slopes are 0, -1 and -b/a before rounding.
	if last := min(end, high-n, (budget-a*n)/b); last >= j {
		twice += n * (last - j + 1) * (base + b*(j+last) + a*n)
		j = last + 1
	}
	if last := min(end, (budget-a*high)/(b-a)); last >= j {
		k := high - j
		twice += blendStripCJ(last-j+1, k, 1, base+2*b*j+a*k, 2*b-a)
		j = last + 1
	}

	// For the budget cap, advancing j by a lowers floor((budget-b*j)/a)
	// by exactly b. The second factor rises by a*b. At most six such
	// progressions cover every remaining j, without a divisibility test.
	if j <= end {
		count := end - j + 1
		whole, extra := count/a, count%a
		for r := int64(0); r < min(a, count); r++ {
			length := whole
			if r < extra {
				length++
			}
			k := (budget - b*(j+r)) / a
			twice += blendStripCJ(length, k, b, base+2*b*(j+r)+a*k, a*b)
		}
	}
	return big.NewInt(twice / 2)
}
