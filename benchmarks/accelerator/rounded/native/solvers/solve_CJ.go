package main

import (
	"math/big"
	"math/bits"
)

// d is positive. A negative remainder needs one step towards minus infinity.
func floorCJ(a, d int64) (int64, int64) {
	q, r := a/d, a%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// 0 <= a,b < d, so a*(n-1)+b < n*d <= 10^30 and the quotient fits.
func heightCJ(n, a, b, d int64) int64 {
	hi, lo := bits.Mul64(uint64(a), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	q, _ := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q)
}

// W(x,j) = p + q*x + r*j + s*x² + t*x*j + u*j² is the cost
// difference from height j to j+1. Two local buffers alternate.
type stripCJ struct{ p, q, r, s, t, u big.Int }

// Substitute W(x,k*x+v+step*j) and exchange axes. For a descending
// step the caller has already lowered v by one to price the crossed unit.
func turnCJ(out, in *stripCJ, k, v int64, reverse, cubic bool) {
	slope, offset := big.NewInt(k), big.NewInt(v)
	if cubic {
		out.q.Mul(&in.u, offset)
		out.p.Add(&in.r, &out.q).Mul(&out.p, offset).Add(&out.p, &in.p)
		out.q.Lsh(&out.q, 1).Add(&out.q, &in.r)
		out.r.Mul(&out.q, slope).Add(&out.r, &in.q)
		out.s.Mul(&in.t, offset)
		out.r.Add(&out.r, &out.s)
		out.s.Set(&in.u)
		out.t.Mul(&in.u, slope)
		out.u.Add(&in.t, &out.t).Mul(&out.u, slope).Add(&out.u, &in.s)
		out.t.Lsh(&out.t, 1).Add(&out.t, &in.t)
		if reverse {
			out.t.Neg(&out.t)
		}
	} else {
		out.p.Mul(&in.r, offset).Add(&out.p, &in.p)
		out.q.Set(&in.r)
		out.r.Mul(&in.r, slope).Add(&out.r, &in.q)
	}
	if reverse {
		out.q.Neg(&out.q)
	}
}

// Each extra factor of Y=k*x+m uses the two adjacent lower moments.
func momentCJ(z, higher, lower, k, m, tmp *big.Int) {
	z.Mul(k, higher)
	if m.Sign() != 0 {
		z.Add(z, tmp.Mul(m, lower))
	}
}

func solveCJ(n, a, b, d int64, c [10]int64) *big.Int {
	total := new(big.Int)
	if n <= 2 {
		// x is zero or one. Each grouped coefficient is at most 4*10^6
		// in magnitude and the numerator is bounded by 2*10^15.
		var z big.Int
		for x := int64(0); x < n; x++ {
			h, _ := floorCJ(a*x+b, d)
			y := big.NewInt(h)
			z.Mul(y, big.NewInt(c[9])).Add(&z, big.NewInt(c[5]+x*c[8]))
			z.Mul(&z, y).Add(&z, big.NewInt(c[2]+x*(c[4]+c[7])))
			z.Mul(&z, y).Add(&z, big.NewInt(c[0]+x*(c[1]+c[3]+c[6])))
			total.Add(total, &z)
		}
		return total
	}

	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	mixed := cubic || c[4] != 0 || c[5] != 0
	w, next := new(stripCJ), new(stripCJ)
	// Initial differences have magnitude at most 5*10^6.
	w.p.SetInt64(c[2] + c[5] + c[9])
	w.q.SetInt64(c[4] + c[8])
	w.r.SetInt64(2*c[5] + 3*c[9])
	w.s.SetInt64(c[7])
	w.t.SetInt64(2 * c[8])
	w.u.SetInt64(3 * c[9])

	var sx, sx2, sx3, sy, sxy, sy2, sx2y, sxy2, sy3 big.Int
	var tmp, term, pairs big.Int
	first, subtract := true, false
	for {
		count := big.NewInt(n)
		sx.Mul(count, big.NewInt(n-1)).Rsh(&sx, 1)
		if mixed || first && c[3] != 0 {
			sx2.Mul(&sx, big.NewInt(2*n-1)).Quo(&sx2, big.NewInt(3))
		}
		if cubic || first && c[6] != 0 {
			sx3.Mul(&sx, &sx)
		}
		if first {
			total.Mul(count, big.NewInt(c[0]))
			total.Add(total, tmp.Mul(&sx, big.NewInt(c[1])))
			total.Add(total, tmp.Mul(&sx2, big.NewInt(c[3])))
			total.Add(total, tmp.Mul(&sx3, big.NewInt(c[6])))
			if !mixed && c[2] == 0 {
				return total
			}
			first = false
		}

		// The new intercept is below 2*d, so |v| <= 2*10^15 and
		// |v +/- h| <= 3*10^15. Reflection halves the denominator
		// or better, preserving exact ties by complementing off.
		k, rem := floorCJ(a, d)
		v, off := floorCJ(b, d)
		reverse := 2*rem > d
		if reverse {
			k, rem, off = k+1, d-rem, d-1-off
		}
		h := heightCJ(n, rem, off, d)
		if h == 0 && k == 0 && v == 0 {
			return total
		}
		m := v + h
		if reverse {
			m = v - h
		}

		// Fill to Y=k*x+m. The sums of j and j² over a column are
		// Y(Y-1)/2 and (Y³-Y)/3 - Y(Y-1)/2, also for signed heights.
		slope, offset := big.NewInt(k), big.NewInt(m)
		momentCJ(&sy, &sx, count, slope, offset, &tmp)
		term.Mul(&w.p, &sy)
		if mixed {
			momentCJ(&sxy, &sx2, &sx, slope, offset, &tmp)
			momentCJ(&sy2, &sxy, &sy, slope, offset, &tmp)
			pairs.Sub(&sy2, &sy).Rsh(&pairs, 1)
			term.Add(&term, tmp.Mul(&w.q, &sxy))
			term.Add(&term, tmp.Mul(&w.r, &pairs))
			if cubic {
				momentCJ(&sx2y, &sx3, &sx2, slope, offset, &tmp)
				momentCJ(&sxy2, &sx2y, &sxy, slope, offset, &tmp)
				momentCJ(&sy3, &sxy2, &sy2, slope, offset, &tmp)
				term.Add(&term, tmp.Mul(&w.s, &sx2y))
				sxy2.Sub(&sxy2, &sxy).Rsh(&sxy2, 1)
				term.Add(&term, tmp.Mul(&w.t, &sxy2))
				sy3.Sub(&sy3, &sy).Quo(&sy3, big.NewInt(3)).Sub(&sy3, &pairs)
				term.Add(&term, tmp.Mul(&w.u, &sy3))
			}
		}
		if subtract {
			total.Sub(total, &term)
		} else {
			total.Add(total, &term)
		}
		if h == 0 {
			return total
		}

		// The missing part of strip j is x < floor((d*j+d-off+rem-1)/rem).
		// Undoing a descending strip adds the cost back instead.
		if reverse {
			v--
		} else {
			subtract = !subtract
		}
		if mixed {
			turnCJ(next, w, k, v, reverse, cubic)
			w, next = next, w
		}
		n, a, b, d = h, d, d-off+rem-1, rem
		if n == 1 {
			// Only strip zero remains. Its length L=b/d is positive
			// and at most the previous n. Sum p+r*j+u*j² for j<L.
			length := b / d
			l := big.NewInt(length)
			term.Mul(&w.p, l)
			if mixed {
				pairs.Mul(l, big.NewInt(length-1)).Rsh(&pairs, 1)
				term.Add(&term, tmp.Mul(&w.r, &pairs))
				if cubic {
					pairs.Mul(&pairs, big.NewInt(2*length-1)).Quo(&pairs, big.NewInt(3))
					term.Add(&term, tmp.Mul(&w.u, &pairs))
				}
			}
			if subtract {
				return total.Sub(total, &term)
			}
			return total.Add(total, &term)
		}
	}
}
