package main

import (
	"math/big"
	"math/bits"
)

// The denominator is positive. Return a floor quotient and a nonnegative remainder.
func splitCI(a, d int64) (int64, int64) {
	q, r := a/d, a%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// Initialize sums of 1, x, x² and x³ only through the needed degree.
func powersCI(m *[4]big.Int, n int64, degree int) {
	m[0].SetInt64(n)
	if degree == 0 {
		return
	}
	if n <= 1<<20 {
		// The largest intermediate here is below n³ for n > 1.
		t := n * (n - 1) / 2
		m[1].SetInt64(t)
		if degree >= 2 {
			m[2].SetInt64(t * (2*n - 1) / 3)
		}
	} else {
		m[1].Mul(&m[0], big.NewInt(n-1)).Rsh(&m[1], 1)
		if degree >= 2 {
			m[2].Mul(&m[1], big.NewInt(2*n-1)).Quo(&m[2], big.NewInt(3))
		}
	}
	if degree == 3 {
		m[3].Mul(&m[1], &m[1])
	}
}

// Advance a row of sums of x^i * binom(k*x+w,j) to order j+1.
// Call with intercept w-j. The caller handles the exact division by j+1.
func advanceCI(m *[4]big.Int, size int, k, intercept int64, tmp *big.Int) {
	ka, wb := big.NewInt(k), big.NewInt(intercept)
	for i := 0; i < size; i++ {
		m[i].Mul(&m[i], wb)
		if k != 0 {
			m[i].Add(&m[i], tmp.Mul(&m[i+1], ka))
		}
	}
}

func solveCI(n, a, b, d int64, c [10]int64) *big.Int {
	out := new(big.Int)
	if n == 0 {
		return out
	}
	// At most 32 * 10 terms of magnitude at most 10^6 * 3000³.
	// The monotone line has |a*x+b| <= 32*10^15 on this short domain.
	if n <= 32 {
		first, _ := splitCI(b, d)
		last, _ := splitCI(a*(n-1)+b, d)
		if min(first, last) >= -3000 && max(first, last) <= 3000 {
			var total int64
			for x := int64(0); x < n; x++ {
				y, _ := splitCI(a*x+b, d)
				total += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			}
			return out.SetInt64(total)
		}
	}

	degree := 0
	switch {
	case c[7] != 0 || c[8] != 0 || c[9] != 0:
		degree = 3
	case c[4] != 0 || c[5] != 0:
		degree = 2
	case c[2] != 0:
		degree = 1
	}
	var m [4]big.Int
	var tmp, aux big.Int
	add := func(coef, val *big.Int) {
		if coef.Sign() != 0 {
			out.Add(out, tmp.Mul(coef, val))
		}
	}
	order := degree
	for i, j := range [4]int{0, 1, 3, 6} {
		if c[j] != 0 {
			order = max(order, i)
		}
	}
	powersCI(&m, n, order)
	for i, j := range [4]int{0, 1, 3, 6} {
		add(big.NewInt(c[j]), &m[i])
	}
	if degree == 0 {
		return out
	}

	// The first difference in y is W(x,j) = p+qx+rj+sx²+txj+uj².
	// Its initial coefficients have magnitude at most 5*10^6.
	// Its signed prefix to Y uses binom(Y,1), binom(Y,2), binom(Y,3)
	// with weights p+qx+sx², r+u+tx, 2u. This also holds for Y<0.
	p, q, r := big.NewInt(c[2]+c[5]+c[9]), big.NewInt(c[4]+c[8]), big.NewInt(2*c[5]+3*c[9])
	s, t, u := big.NewInt(c[7]), big.NewInt(2*c[8]), big.NewInt(3*c[9])
	for {
		k, ar := splitCI(a, d)
		v, br := splitCI(b, d)
		reverse := ar+ar > d
		if reverse {
			// Reflect the residual floor, preserving exact integer ties.
			k, ar, br = k+1, d-ar, d-1-br
		}
		// Write y = k*x+v+e*floor((ar*x+br)/d), with e=-1 when reflected.
		// The floor rises from zero to h. Its last numerator is below
		// d*n <= 10^30, so the quotient fits and hi+carry < d.
		hi, lo := bits.Mul64(uint64(ar), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(br), 0)
		height, _ := bits.Div64(hi+carry, lo, uint64(d))
		h := int64(height)
		w := v + h
		if reverse {
			w = v - h
		}

		// First charge the affine edge Y=k*x+w. Sums of binomials
		// advance in place since column i only needs itself and i+1.
		if k != 0 || w != 0 {
			advanceCI(&m, degree, k, w, &tmp)
			add(p, &m[0])
			add(q, &m[1])
			add(s, &m[2])
			// Higher orders vanish when the weight is independent of j.
			if t.Sign() != 0 || u.Sign() != 0 {
				advanceCI(&m, 2, k, w-1, &tmp)
				m[0].Rsh(&m[0], 1)
				add(aux.Add(r, u), &m[0])
				m[1].Rsh(&m[1], 1)
				add(t, &m[1])
				if u.Sign() != 0 {
					advanceCI(&m, 1, k, w-2, &tmp)
					m[0].Quo(&m[0], big.NewInt(3))
					add(aux.Lsh(u, 1), &m[0])
				}
			} else if r.Sign() != 0 {
				advanceCI(&m, 1, k, w-1, &tmp)
				add(r, m[0].Rsh(&m[0], 1))
			}
		}
		if h == 0 {
			return out
		}

		// Undo each excess strip j from the actual floor through h-1.
		// It covers x < floor((d*j+d-br+ar-1)/ar). Swapping axes gives
		// -e*W(x,k*x+z+e*j), with z=v for +1 and v-1 for -1.
		if degree >= 2 {
			if reverse {
				v--
			}
			z, slope := big.NewInt(v), big.NewInt(k)
			if degree == 3 {
				tmp.Mul(z, u)
				r.Add(r, &tmp)
				p.Add(p, aux.Mul(z, r))
				r.Add(r, &tmp)
				q.Add(q, tmp.Mul(z, t))
				tmp.Mul(slope, u)
				t.Add(t, &tmp)
				s.Add(s, aux.Mul(slope, t))
				t.Add(t, &tmp).Neg(t)
				s, u = u, s
				if !reverse {
					s.Neg(s)
					u.Neg(u)
				}
			} else {
				p.Add(p, tmp.Mul(z, r))
			}
			q.Add(q, tmp.Mul(slope, r))
			q, r = r, q
			q.Neg(q)
			if !reverse {
				r.Neg(r)
			}
		}
		if !reverse {
			p.Neg(p)
		}
		offset := d - br + ar - 1
		if h == 1 {
			// Only strip j=0 remains. Sum its quadratic over the prefix.
			powersCI(&m, offset/ar, degree-1)
			add(p, &m[0])
			add(r, &m[1])
			add(u, &m[2])
			return out
		}
		// All recurrence parameters stay small. ar <= d/2, h <= n,
		// the new intercept is below 2*d and |k|, |v| <= 2*10^15+1.
		n, a, b, d = h, d, offset, ar
		powersCI(&m, n, degree)
	}
}
