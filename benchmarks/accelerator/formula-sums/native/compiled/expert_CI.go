package main

import "math/big"

type ratesCI struct {
	setup, mug, plate int64
}

// Each column fixes p plates and includes 1 through u mugs. Its cost
// is u*v/2 where v = 2*(setup + plate*p) + mug*(u+1). Both u and v
// progress linearly. Summing their product around the midpoint gives
// the expression below, scaled by 24 to defer division until the end.
func (r ratesCI) stripCI(count, u, p, du, dp int64) int64 {
	if count <= 0 {
		return 0
	}
	twiceU := 2*u + (count-1)*du
	twiceP := 2*p + (count-1)*dp
	twiceV := 4*r.setup + 2*r.plate*twiceP + r.mug*(twiceU+2)
	dv := 2*r.plate*dp + r.mug*du
	// At most 1200 columns, twiceU <= 3200, twiceV < 426000,
	// |du| <= 7 and |dv| <= 895. Each scaled strip fits in 1.6e13,
	// and at most eight strips are added or subtracted.
	return count * (3*twiceU*twiceV + (count*count-1)*du*dv)
}

func expertCI(p map[string]int64) *big.Int {
	n, h := p["n"], p["h"]
	if n == 0 || h == 0 {
		return new(big.Int)
	}
	r := ratesCI{p["setup"], p["mug"], p["plate"]}
	span, least := p["span"], p["least"]
	mw, pw := p["mw"], p["pw"]

	// The generated area and load limits both pass through (m, k).
	// Since 1 <= pw/mw < span, above k plates the area binds. Each
	// extra plate removes span mugs and reduces the count by span-1.
	m, k := 1+n/2, 1+h/2
	extra := min(h-k, (m-1)/span, (m+k-least)/(span-1))
	total := r.stripCI(extra, m-span, k+1, -span, 1)

	// At k-j plates the load allows m + floor(j*pw/mw) mugs. This
	// gains at least one mug per lost plate until the stock cap n.
	// Thus only stock can rule out small plate counts.
	lo := max(int64(1), least-n)
	partial := min(k-lo+1, ((n-m)*mw+pw-1)/pw)
	total += r.stripCI(k-lo+1-partial, n, lo, 0, 1)
	// Separate offsets by residue so that each step adds exactly pw mugs.
	for j := int64(0); j < min(mw, partial); j++ {
		count := 1 + (partial-1-j)/mw
		total += r.stripCI(count, m+j*pw/mw, k-j, pw, -mw)
	}

	// Remove prefixes whose combined piece count is below the minimum.
	last := min(k+extra, least-2)
	total -= r.stripCI(last-lo+1, least-lo-1, lo, -1, 1)
	return big.NewInt(total / 24)
}
