package main

import (
	"math/big"
	"math/bits"
)

func divmodBU(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		q--
		r += d
	}
	return q, r
}

// The numerator is less than d*n <= 10^30. Its high word is below d,
// and both the quotient and remainder fit in an int64.
func heightBU(n, r, s, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(r), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(s), 0)
	q, rem := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q), int64(rem)
}

// m[j][i] accumulates x^i y^j. Each reduction has only one child, so
// the whole calculation can reuse the same table as it unwinds.
type totalsBU struct {
	m               [4][4]big.Int
	scalar, product big.Int
}

func (t *totalsBU) addBU(dst, src *big.Int, k int64) {
	if k == 0 || src.Sign() == 0 {
		return
	}
	switch k {
	case 1:
		dst.Add(dst, src)
	case -1:
		dst.Sub(dst, src)
	default:
		dst.Add(dst, t.product.Mul(src, t.scalar.SetInt64(k)))
	}
}

func (t *totalsBU) powersBU(n int64, degree int) {
	p := &t.m[0]
	p[0].SetInt64(n)
	if degree == 0 {
		return
	}
	// Up to 2^16 terms, sx < 2^31, sx*(2*n-1) < 2^48 and sx^2 < 2^62.
	if n <= 1<<16 {
		sx := n * (n - 1) / 2
		p[1].SetInt64(sx)
		if degree >= 2 {
			p[2].SetInt64(sx * (2*n - 1) / 3)
		}
		if degree >= 3 {
			p[3].SetInt64(sx * sx)
		}
		return
	}
	p[1].Mul(&p[0], t.scalar.SetInt64(n-1))
	p[1].Rsh(&p[1], 1)
	if degree >= 2 {
		p[2].Mul(&p[1], t.scalar.SetInt64(2*n-1))
		p[2].Quo(&p[2], t.scalar.SetInt64(3))
	}
	if degree >= 3 {
		p[3].Mul(&p[1], &p[1])
	}
}

// At level h-k the last W(k) columns contribute. Convert moments of
// (k,W) into moments of (x,z) using suffix sums and level differences.
func (t *totalsBU) stripsBU(n, h int64, order int) {
	m := &t.m
	w, kw, ww := &m[1][0], &m[1][1], &m[2][0]
	edge, level := 2*n-1, 2*h-1

	// The child's pure powers of k are free to use as scratch.
	xz := m[0][0].Mul(w, t.scalar.SetInt64(edge))
	xz.Sub(xz, ww)
	xz.Rsh(xz, 1) // W*(2*n-1-W) is even for every width.
	if order == 3 {
		kkw, kww, www := &m[1][2], &m[2][1], &m[3][0]
		t.addBU(kww, xz, level)
		t.addBU(kww, kw, -edge)

		// Each suffix contributes (W^3-W)/3 to the sum of
		// (x-n)(x-n+1). The three consecutive factors divide exactly.
		correction := m[0][1].Sub(www, w)
		correction.Quo(correction, t.scalar.SetInt64(3))

		// At level h-k, the increment of the cube is 3(h-k)(h-k-1)+1.
		www.Mul(w, t.scalar.SetInt64(h))
		www.Mul(www, t.scalar.SetInt64(h-1))
		www.Add(www, kkw)
		t.addBU(www, kw, -level)
		www.Mul(www, t.scalar.SetInt64(3))
		www.Add(www, w)

		kkw.Mul(w, t.scalar.SetInt64(-n))
		kkw.Mul(kkw, t.scalar.SetInt64(n-1))
		t.addBU(kkw, xz, edge)
		kkw.Add(kkw, correction)
	}
	ww.Mul(w, t.scalar.SetInt64(level))
	t.addBU(ww, kw, -2)
	kw.Set(xz)
}

// Write y = u*x + v +/- z. Reflect a steep residual so that every
// recursive denominator is at most half its predecessor. Parameters
// and doubled lengths stay within 2*10^15 throughout the reductions.
func (t *totalsBU) reduceBU(n, a, b, d int64, order, pure int) {
	u, r := divmodBU(a, d)
	v, s := divmodBU(b, d)
	flip := 2*r > d
	if flip {
		u, r, s = u+1, d-r, d-1-s
	}

	if r != 0 {
		h, rem := heightBU(n, r, s, d)
		if h > 0 {
			// W(k) = floor((d*k + rem + r)/r). The next intercept
			// stays below 2*d, so every signed parameter fits in int64.
			if h == 1 {
				// Only k = 0 occurs. All moments still start at zero.
				w := t.m[1][0].SetInt64((rem + r) / r)
				if order >= 2 {
					t.m[2][0].Mul(w, w)
				}
				if order == 3 {
					t.m[3][0].Mul(w, &t.m[2][0])
				}
			} else {
				t.reduceBU(h, d, rem+r, r, order, -1)
			}
			if order >= 2 {
				t.stripsBU(n, h, order)
			}
			if flip {
				for j := 1; j <= order; j += 2 {
					for i := 0; i+j <= order; i++ {
						z := &t.m[j][i]
						z.Neg(z)
					}
				}
			}
		}
	}

	if u == 0 && v == 0 {
		if pure >= 0 {
			t.powersBU(n, pure)
		}
		return
	}
	need := order
	if u == 0 {
		need--
	}
	t.powersBU(n, max(need, pure))

	// Replace one signed residual factor at a time by y = z + u*x + v.
	// After pass p, row j >= p represents z^(p-1) * y^(j-p+1).
	for pass := order; pass >= 1; pass-- {
		for j := pass; j <= order; j++ {
			for i := 0; i+j <= order; i++ {
				dst := &t.m[j][i]
				t.addBU(dst, &t.m[j-1][i+1], u)
				t.addBU(dst, &t.m[j-1][i], v)
			}
		}
	}
}

func solveBU(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if n <= 2 {
		y, _ := divmodBU(b, d)
		var z int64
		if n == 2 {
			z, _ = divmodBU(a+b, d)
		}
		// Both points together use at most 2*10^6*(4+3B+2B^2+B^3)
		// in absolute terms, below 2^61 at B = 10000.
		if y >= -10000 && y <= 10000 && z >= -10000 && z <= 10000 {
			result := c[0] + y*(c[2]+y*(c[5]+y*c[9]))
			if n == 2 {
				result += c[0] + c[1] + c[3] + c[6] + z*(c[2]+c[4]+c[7]+z*(c[5]+c[8]+z*c[9]))
			}
			return big.NewInt(result)
		}
	}

	order, pure := 0, 0
	switch {
	case c[7] != 0 || c[8] != 0 || c[9] != 0:
		order = 3
	case c[4] != 0 || c[5] != 0:
		order = 2
	case c[2] != 0:
		order = 1
	}
	switch {
	case c[6] != 0:
		pure = 3
	case c[3] != 0:
		pure = 2
	case c[1] != 0:
		pure = 1
	}
	var t totalsBU
	if order == 0 {
		t.powersBU(n, pure)
	} else {
		t.reduceBU(n, a, b, d, order, pure)
	}
	result := new(big.Int)
	k := 0
	for degree := 0; degree <= 3; degree++ {
		for j := 0; j <= degree; j++ {
			if c[k] != 0 {
				t.addBU(result, &t.m[j][degree-j], c[k])
			}
			k++
		}
	}
	return result
}
