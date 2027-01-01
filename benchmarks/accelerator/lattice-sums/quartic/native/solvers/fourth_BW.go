package main

import (
	"math/big"
	"math/bits"
)

// Row j, column i stores the coefficient of x^i y^j in a cubic.
// The first edge borrows coefficients of (P(x,y)-P(x,0))/y. All later
// edges use private storage for the forward difference in y instead.
type polyBW [4][4]*big.Int

type workBW struct {
	power                             [5]big.Int
	row                               [4]big.Int
	product, value, edge, less, small big.Int
}

// Sums of x^i on [0,n). When n <= 2^12 even the intermediate
// S2*(6*S1-1) is bounded by n^5 <= 2^60. Use big products above that.
func (w *workBW) powersBW(n int64, top int) {
	s := &w.power
	s[0].SetInt64(n)
	if top < 1 {
		return
	}
	if n <= 4096 {
		t := n * (n - 1) / 2
		v := t * (2*n - 1) / 3
		s[1].SetInt64(t)
		s[2].SetInt64(v)
		s[3].SetInt64(t * t)
		if top == 4 {
			s[4].SetInt64(v * (6*t - 1) / 5)
		}
		return
	}
	s[1].Mul(&s[0], w.small.SetInt64(n-1))
	s[1].Rsh(&s[1], 1)
	if top == 1 {
		return
	}
	s[2].Mul(&s[1], w.small.SetInt64(2*n-1))
	s[2].Quo(&s[2], big.NewInt(3))
	if top >= 3 {
		s[3].Mul(&s[1], &s[1])
	}
	if top == 4 {
		w.value.Mul(&s[1], big.NewInt(6))
		w.value.Sub(&w.value, big.NewInt(1))
		s[4].Mul(&w.value, &s[2])
		s[4].Quo(&s[4], big.NewInt(5))
	}
}

// Sum the straight edge y=u*x+r. Initially use the original polynomial
// without its pure x terms. Subsequently the cubic is U+Vy+Wy²+Jy³ and
// we need 12 times its prefix over [0,y), also valid for negative y.
// That prefix times 12 is y*(12U+(y-1)*(6V-2W+y*(4W+3*(y-1)*J))).
// Fold the linear factors in descending x order, keeping the outer y.
func (w *workBW) straightBW(p *polyBW, u, r *big.Int, degree int, initial bool) {
	w.edge.SetInt64(0)
	if u.Sign() == 0 && r.Sign() == 0 {
		return
	}
	q := &w.row
	if initial {
		q[0].Set(p[degree][0])
	} else {
		q[0].Mul(p[degree][0], w.small.SetInt64(12/int64(degree+1)))
		w.less.Sub(r, big.NewInt(1))
	}
	t, z := &w.product, &w.value
	for j := degree - 1; j >= 0; j-- {
		offset := r
		if !initial {
			w.small.SetInt64(12 / int64(j+1))
			if j != 1 {
				offset = &w.less
			}
		}
		for i := degree - j; i >= 0; i-- {
			if initial {
				z.Set(p[j][i])
			} else {
				z.Mul(p[j][i], &w.small)
				if j == 1 && i < 2 {
					z.Sub(z, t.Lsh(p[2][i], 1))
				}
			}
			if i < degree-j && offset.Sign() != 0 {
				z.Add(z, t.Mul(&q[i], offset))
			}
			if i > 0 && u.Sign() != 0 {
				z.Add(z, t.Mul(&q[i-1], u))
			}
			q[i].Set(z)
		}
	}
	for i := 0; i <= degree; i++ {
		if q[i].Sign() == 0 {
			continue
		}
		z.Mul(&w.power[i], r)
		if u.Sign() != 0 {
			z.Add(z, t.Mul(&w.power[i+1], u))
		}
		w.edge.Add(&w.edge, t.Mul(z, &q[i]))
	}
}

// Replace the borrowed powers by the coefficients of P(x,y+1)-P(x,y).
// Every pointer in the result is private, even if the inputs all alias.
func (w *workBW) differenceBW(c [15]*big.Int, a *[10]big.Int) polyBW {
	a[0].Add(c[2], c[5])
	a[0].Add(&a[0], c[9])
	a[0].Add(&a[0], c[14])
	a[1].Add(c[4], c[8])
	a[1].Add(&a[1], c[13])
	a[2].Add(c[7], c[12])
	a[3].Set(c[11])
	a[9].Lsh(c[14], 2)
	a[8].Mul(c[13], big.NewInt(3))
	a[7].Mul(c[9], big.NewInt(3))
	a[4].Lsh(c[5], 1)
	a[4].Add(&a[4], &a[7])
	a[4].Add(&a[4], &a[9])
	a[5].Lsh(c[8], 1)
	a[5].Add(&a[5], &a[8])
	a[6].Lsh(c[12], 1)
	a[7].Add(&a[7], w.product.Mul(c[14], big.NewInt(6)))
	return polyBW{{&a[0], &a[1], &a[2], &a[3]}, {&a[4], &a[5], &a[6]}, {&a[7], &a[8]}, {&a[9]}}
}

// Shift a univariate cubic by k in place using nested multiplication.
// b,c,d are in ascending degree, with absent high coefficients nil.
func (w *workBW) shiftBW(a, b, c, d, k *big.Int) {
	t, v := &w.product, &w.value
	if d != nil && d.Sign() != 0 {
		v.Mul(d, k)
		c.Add(c, v)
		b.Add(b, t.Mul(c, k))
		a.Add(a, t.Mul(b, k))
		c.Add(c, v)
		b.Add(b, t.Mul(c, k))
		c.Add(c, v)
	} else if c != nil && c.Sign() != 0 {
		v.Mul(c, k)
		b.Add(b, v)
		a.Add(a, t.Mul(b, k))
		b.Add(b, v)
	} else if b.Sign() != 0 {
		a.Add(a, t.Mul(b, k))
	}
}

// Substitute y = u*x+v +/- t in the forward difference. Shifting
// each fixed-x-degree column handles v. Shifting each homogeneous
// degree separately then folds in u*x.
func (w *workBW) substituteBW(p *polyBW, u, v *big.Int, reflected bool) {
	if v.Sign() != 0 {
		w.shiftBW(p[0][0], p[1][0], p[2][0], p[3][0], v)
		w.shiftBW(p[0][1], p[1][1], p[2][1], nil, v)
		w.shiftBW(p[0][2], p[1][2], nil, nil, v)
	}
	if u.Sign() != 0 {
		w.shiftBW(p[0][3], p[1][2], p[2][1], p[3][0], u)
		w.shiftBW(p[0][2], p[1][1], p[2][0], nil, u)
		w.shiftBW(p[0][1], p[1][0], nil, nil, u)
	}
	if reflected {
		for i := 0; i < 3; i++ {
			p[1][i].Neg(p[1][i])
		}
		p[3][0].Neg(p[3][0])
	}
}

// Here 0 <= a <= d/2 and 0 <= b < d. The quotient fits in n,
// so the high word of the dividend is strictly smaller than d.
func heightBW(n, a, b, d int64) int64 {
	hi, lo := bits.Mul64(uint64(n-1), uint64(a))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	hi += carry
	if hi == 0 {
		return int64(lo / uint64(d))
	}
	q, _ := bits.Div64(hi, lo, uint64(d))
	return int64(q)
}

func fourthBW(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	ans := new(big.Int)
	if n == 0 {
		return ans
	}
	var v, rem, u, r big.Int
	if n <= 3 {
		// x = 0, 1 or 2. Compute each y row by Horner's rule.
		// a*x has magnitude at most 2*10^15.
		for x := int64(0); x < n; x++ {
			v.Add(b, u.SetInt64(a*x))
			v.Div(&v, big.NewInt(d))
			r.Set(c[14])
			for j := 3; j >= 0; j-- {
				rem.Mul(&r, &v)
				r.Add(&rem, c[j*(j+3)/2])
				if x != 0 {
					for i := 1; i <= 4-j; i++ {
						k := (i+j)*(i+j+1)/2 + j
						r.Add(&r, rem.Lsh(c[k], uint(int64(i)*(x-1))))
					}
				}
			}
			ans.Add(ans, &r)
		}
		return ans
	}

	// The total degree of a forward difference cannot increase under
	// the affine changes of variables. Pure x terms enter only once.
	degree := -1
	for k := 4; k > 0 && degree < 0; k-- {
		for j := 1; j <= k; j++ {
			if c[k*(k+1)/2+j].Sign() != 0 {
				degree = k - 1
				break
			}
		}
	}
	v.DivMod(b, big.NewInt(d), &rem)
	var w workBW
	var storage [10]big.Int
	p := polyBW{{c[2], c[4], c[7], c[11]}, {c[5], c[8], c[12]}, {c[9], c[13]}, {c[14]}}
	initial, negative := true, false
	offset := rem.Int64()
	for {
		// Use the nearest integer slope. Reflect the fractional
		// staircase if necessary so the next modulus at least halves.
		slope := a / d
		a %= d
		if a < 0 {
			a += d
			slope--
		}
		reflected := 2*a > d
		if reflected {
			slope++
			a, offset = d-a, d-1-offset
		}
		u.SetInt64(slope)
		h := heightBW(n, a, offset, d)
		r.SetInt64(h)
		if reflected {
			r.Sub(&v, &r)
		} else {
			r.Add(&v, &r)
		}

		top := degree
		if slope != 0 {
			top++
		}
		if initial {
			for k := 4; k > top; k-- {
				if c[k*(k+1)/2].Sign() != 0 {
					top = k
					break
				}
			}
		}
		w.powersBW(n, top)
		if initial {
			for i, k := range [...]int{0, 1, 3, 6, 10} {
				if c[k].Sign() != 0 {
					ans.Add(ans, w.product.Mul(c[k], &w.power[i]))
				}
			}
		}
		if degree < 0 {
			return ans
		}
		w.straightBW(&p, &u, &r, degree, initial)
		if negative {
			ans.Sub(ans, &w.edge)
		} else {
			ans.Add(ans, &w.edge)
		}
		if h == 0 {
			if !initial {
				ans.Quo(ans, big.NewInt(12))
			}
			return ans
		}
		if initial {
			p = w.differenceBW(c, &storage)
			initial = false
			ans.Mul(ans, big.NewInt(12))
		}

		// Level t<h is missing for x < floor((d*t+next)/a).
		// Subtract its forward differences, or add them back from
		// the low edge for a reflected staircase.
		next := d - offset + a - 1
		if reflected {
			v.Sub(&v, big.NewInt(1))
		} else {
			negative = !negative
		}
		w.substituteBW(&p, &u, &v, reflected)
		if h <= 2 {
			ans.Quo(ans, big.NewInt(12))
			for t := int64(0); t < h; t++ {
				// t<=1 implies d*t+next <= 2*d+a.
				w.powersBW((d*t+next)/a, degree)
				for i := 0; i <= degree; i++ {
					w.value.Set(p[0][i])
					if t == 1 {
						for j := 1; j <= degree-i; j++ {
							w.value.Add(&w.value, p[j][i])
						}
					}
					w.product.Mul(&w.value, &w.power[i])
					if negative {
						ans.Sub(ans, &w.product)
					} else {
						ans.Add(ans, &w.product)
					}
				}
			}
			return ans
		}

		// The next cost is a prefix of the transformed cubic. Its
		// forward difference is just that cubic with x and t swapped.
		p[0][1], p[1][0] = p[1][0], p[0][1]
		p[0][2], p[2][0] = p[2][0], p[0][2]
		p[0][3], p[3][0] = p[3][0], p[0][3]
		p[1][2], p[2][1] = p[2][1], p[1][2]
		n, a, d = h, d, a
		v.SetInt64(next / d)
		offset = next % d
	}
}
