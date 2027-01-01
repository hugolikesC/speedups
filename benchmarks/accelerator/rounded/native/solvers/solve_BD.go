package main

import (
	"math/big"
	"math/bits"
)

func floorBD(a, d int64) (int64, int64) {
	if a >= 0 && a < d {
		return 0, a
	}
	q, r := a/d, a%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// The ten totals use the same triangular order as the input coefficients.
// Here n and the absolute values of both endpoint heights are at most B = 8192.
// Monotonicity bounds every height, and every recursive height is a suffix
// length at most n. After normalization 0 <= z <= x and |u*x| <= 3B.
// In yyy the two parentheses multiplied by u and v contribute at most
// 21*B^4 and 7*B^4 respectively. All other expansions use fewer terms
// and the moment numerators fit within 64*B^4 = 2^58.
// The normalized numerator fits too, since B*10^15 < 2^63.
func smallBD(n, a, b, d int64) [10]int64 {
	u, a := floorBD(a, d)
	v, b := floorBD(b, d)
	edge := 2*n - 1
	tri := n * (n - 1) / 2
	sq := tri * edge / 3
	cube := tri * tri
	var z, xz, zz, xxz, xzz, zzz int64
	top := a*(n-1) + b
	if top >= d {
		h, r := top/d, top%d
		s := smallBD(h, d, r+a, a)
		z = s[2]
		xz = (edge*z - s[5]) / 2
		zz = (2*h-1)*z - 2*s[4]
		xxz = edge*xz - n*(n-1)*z + (s[9]-z)/3
		xzz = (2*h-1)*xz - edge*s[4] + s[8]
		zzz = z + 3*(h*(h-1)*z-(2*h-1)*s[4]+s[7])
	}
	y := z + u*tri + v*n
	xy := xz + u*sq + v*tri
	xxy := xxz + u*cube + v*sq
	// Factor the differences y²-z² and y³-z³ using y-z = u*x+v.
	yy := zz + u*(xy+xz) + v*(y+z)
	xyy := xzz + u*(xxy+xxz) + v*(xy+xz)
	yyy := zzz + u*(xyy+2*xzz+u*xxz+v*xz) + v*(yy+2*zz+u*xz+v*z)
	return [10]int64{n, tri, y, sq, xy, yy, cube, xxy, xyy, yyy}
}

// Reuse the same moments and arithmetic temporaries through all reductions.
type sumsBD struct {
	m          [10]big.Int
	p, q, r, s big.Int
}

func (w *sumsBD) powersBD(n int64, degree int) {
	m := &w.m
	m[0].SetInt64(n)
	if degree == 0 {
		return
	}
	m[1].Mul(&m[0], big.NewInt(n-1))
	m[1].Rsh(&m[1], 1)
	if degree >= 2 {
		m[3].Mul(&m[1], big.NewInt(2*n-1))
		m[3].Quo(&m[3], big.NewInt(3))
	}
	if degree == 3 {
		m[6].Mul(&m[1], &m[1])
	}
}

// Translate one sequence of moments by the binomial theorem, highest
// power first. The indices select terms with common total degree when
// adding u*x, or common x exponent when adding v.
func (w *sumsBD) shiftBD(k int64, degree, zero, one, two, three int) {
	m := &w.m
	p, q, r, s := &w.p, &w.q, &w.r, &w.s
	t := big.NewInt(k)
	p.Mul(&m[zero], t)
	if degree >= 2 {
		q.Lsh(&m[one], 1)
		q.Add(q, p)
		if degree == 3 {
			r.Add(q, &m[one])
			r.Mul(r, t)
			s.Mul(&m[two], big.NewInt(3))
			r.Add(r, s)
			r.Mul(r, t)
			m[three].Add(&m[three], r)
		}
		q.Mul(q, t)
		m[two].Add(&m[two], q)
	}
	m[one].Add(&m[one], p)
}

// The recursive moments describe t and suffix length L. A suffix has
// index sum A = ((2n-1)L-L²)/2 and squared index sum
// (2n-1)A - n(n-1)L + (L³-L)/3. Both divisions are exact.
func (w *sumsBD) stripsBD(n, h int64, degree int) {
	m := &w.m
	z, tl, ll := &m[2], &m[4], &m[5]
	xz, tmp, zzz := &w.p, &w.q, &w.r
	edge, high := big.NewInt(2*n-1), big.NewInt(2*h-1)
	xz.Mul(edge, z)
	xz.Sub(xz, ll)
	xz.Rsh(xz, 1)
	if degree == 3 {
		ttl, tll, lll := &m[7], &m[8], &m[9]
		tll.Sub(tll, tmp.Mul(edge, tl))
		tll.Add(tll, tmp.Mul(high, xz))

		zzz.Sub(ttl, tmp.Mul(high, tl))
		tmp.Mul(z, big.NewInt(h))
		zzz.Add(zzz, tmp.Mul(tmp, big.NewInt(h-1)))
		zzz.Mul(zzz, big.NewInt(3))
		zzz.Add(zzz, z)

		ttl.Sub(lll, z)
		ttl.Quo(ttl, big.NewInt(3))
		ttl.Add(ttl, tmp.Mul(edge, xz))
		tmp.Mul(z, big.NewInt(n))
		ttl.Sub(ttl, tmp.Mul(tmp, big.NewInt(n-1)))
		lll.Set(zzz)
	}
	ll.Mul(high, z)
	ll.Sub(ll, tmp.Lsh(tl, 1))
	tl.Set(xz)
}

// Write y = u*x + v + z. Reduce z by counting its horizontal strips,
// then restore the two shifts. The argument pure is the highest requested
// x-only power. A recursive call needs only terms involving suffix lengths.
func (w *sumsBD) reduceBD(n, a, b, d int64, degree, pure int) {
	u, a := floorBD(a, d)
	v, b := floorBD(b, d)
	if n <= 8192 {
		for i, value := range smallBD(n, a, b, d) {
			w.m[i].SetInt64(value)
		}
	} else if a != 0 {
		// The top numerator is below n*d, so the quotient is below
		// n and the 128-by-64 division cannot overflow.
		hi, lo := bits.Mul64(uint64(a), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(b), 0)
		height, rem := bits.Div64(hi+carry, lo, uint64(d))
		if height != 0 {
			// The threshold height-t covers the last 1+floor((d*t+rem)/a)
			// indices. The new intercept is below 2*d and the new
			// denominator decreases as in Euclidean division.
			h := int64(height)
			w.reduceBD(h, d, int64(rem)+a, a, degree, -1)
			if degree >= 2 {
				w.stripsBD(n, h, degree)
			}
		}
	}
	if n > 8192 {
		if u != 0 {
			pure = max(pure, degree)
		} else if v != 0 {
			pure = max(pure, degree-1)
		}
		if pure >= 0 {
			w.powersBD(n, pure)
		}
	}
	if u != 0 {
		w.shiftBD(u, 1, 1, 2, 0, 0)
		if degree >= 2 {
			w.shiftBD(u, 2, 3, 4, 5, 0)
		}
		if degree == 3 {
			w.shiftBD(u, 3, 6, 7, 8, 9)
		}
	}
	if v != 0 {
		w.shiftBD(v, degree, 0, 2, 5, 9)
		if degree >= 2 {
			w.shiftBD(v, degree-1, 1, 4, 8, 0)
		}
		if degree == 3 {
			w.shiftBD(v, 1, 3, 7, 0, 0)
		}
	}
}

// solveBD sums a cubic in x and floor((a*x+b)/d) for 0 <= x < n.
func solveBD(n, a, b, d int64, c [10]int64) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	if c[1]|c[2]|c[3]|c[4]|c[5]|c[6]|c[7]|c[8]|c[9] == 0 {
		return total.Mul(big.NewInt(n), big.NewInt(c[0]))
	}
	var w sumsBD
	if n <= 8192 {
		// Even before division the endpoint magnitudes are at most
		// 8192 * 10^15, so negating either quotient is safe.
		first, _ := floorBD(b, d)
		last, _ := floorBD(a*(n-1)+b, d)
		bound := max(first, -first, last, -last)
		// Monotonicity bounds the whole sum by 8 * 10 * 10^6 * 4096^3.
		if n <= 8 && bound <= 4096 {
			var answer int64
			for x := int64(0); x < n; x++ {
				y, _ := floorBD(a*x+b, d)
				answer += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			}
			return total.SetInt64(answer)
		}
		if bound <= 8192 {
			m := smallBD(n, a, b, d)
			// Ten terms of size at most 10^6 * 900^4 fit together in int64.
			if n <= 900 && bound <= 900 {
				var answer int64
				for i, k := range c {
					answer += k * m[i]
				}
				return total.SetInt64(answer)
			}
			for i, k := range c {
				if k != 0 {
					w.p.SetInt64(m[i])
					total.Add(total, w.q.Mul(&w.p, big.NewInt(k)))
				}
			}
			return total
		}
	}
	pure := 0
	switch {
	case c[6] != 0:
		pure = 3
	case c[3] != 0:
		pure = 2
	case c[1] != 0:
		pure = 1
	}
	switch {
	case c[7]|c[8]|c[9] != 0:
		w.reduceBD(n, a, b, d, 3, pure)
	case c[4]|c[5] != 0:
		w.reduceBD(n, a, b, d, 2, pure)
	case c[2] != 0:
		w.reduceBD(n, a, b, d, 1, pure)
	default:
		w.powersBD(n, pure)
	}
	for i, k := range c {
		switch k {
		case 0:
			continue
		case 1:
			total.Add(total, &w.m[i])
		case -1:
			total.Sub(total, &w.m[i])
		default:
			total.Add(total, w.p.Mul(&w.m[i], big.NewInt(k)))
		}
	}
	return total
}
