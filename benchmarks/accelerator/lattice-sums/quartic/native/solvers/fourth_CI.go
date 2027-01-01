package main

import (
	"math/big"
	"math/bits"
)

// The first edge uses P directly. Subsequent edges sum prefixes of a
// cubic Q, initially P(x,t+1)-P(x,t). Translating and exchanging its
// arguments keeps Q integral. Only its prefix sums need a factor of 12.
type workCI struct {
	m                    [5]big.Int
	tmp, row, edge, less big.Int
}

// Set m[i] to the sum of x^i on [0,n).
func (w *workCI) powersCI(n int64) {
	m := &w.m
	w.edge.SetInt64(0)
	m[0].SetInt64(n)
	if n <= 4096 {
		// Even the numerator of the last moment is below n^5 <= 2^60.
		t := n * (n - 1) / 2
		s := t * (2*n - 1) / 3
		m[1].SetInt64(t)
		m[2].SetInt64(s)
		m[3].SetInt64(t * t)
		m[4].SetInt64(s * (6*t - 1) / 5)
		return
	}
	m[1].Mul(&m[0], big.NewInt(n-1))
	m[1].Rsh(&m[1], 1)
	m[2].Mul(&m[1], big.NewInt(2*n-1))
	m[2].Quo(&m[2], big.NewInt(3))
	m[3].Mul(&m[1], &m[1])
	w.tmp.Mul(&m[1], big.NewInt(6))
	w.tmp.Sub(&w.tmp, big.NewInt(1))
	m[4].Mul(&m[2], &w.tmp)
	m[4].Quo(&m[4], big.NewInt(5))
}

// From sums of x^i W(x), obtain sums of x^i W(x) (u*x+r).
// Walking in ascending order preserves the next higher moment.
func (w *workCI) weightCI(size int, u, r *big.Int) {
	if u.Sign() == 0 {
		for i := 0; i < size; i++ {
			w.m[i].Mul(&w.m[i], r)
		}
		return
	}
	for i := 0; i < size; i++ {
		z := &w.m[i]
		w.tmp.Mul(z, r)
		z.Mul(&w.m[i+1], u)
		z.Add(z, &w.tmp)
	}
}

func (w *workCI) dotCI(coeff []*big.Int, scale int64) {
	w.row.SetInt64(0)
	for i, c := range coeff {
		if c.Sign() != 0 {
			w.tmp.Mul(c, &w.m[i])
			w.row.Add(&w.row, &w.tmp)
		}
	}
	if scale != 1 {
		w.row.Mul(&w.row, big.NewInt(scale))
	}
	w.edge.Add(&w.edge, &w.row)
}

// Q is stored by increasing powers of t, then of x within each row.
// Its four rows have lengths 4,3,2,1. Form them from the nonconstant
// powers of y in P, using fresh receivers even if all inputs alias.
func differenceCI(p [10]*big.Int, dst *[10]big.Int) [10]*big.Int {
	var q [10]*big.Int
	for i := range dst {
		q[i] = &dst[i]
	}
	q[0].Add(p[0], p[4]).Add(q[0], p[7]).Add(q[0], p[9])
	q[1].Add(p[1], p[5]).Add(q[1], p[8])
	q[2].Add(p[2], p[6])
	q[3].Set(p[3])
	q[9].Lsh(p[9], 2)
	q[8].Mul(p[8], big.NewInt(3))
	q[7].Lsh(p[9], 1).Add(q[7], p[7]).Mul(q[7], big.NewInt(3))
	q[6].Lsh(p[6], 1)
	q[5].Lsh(p[5], 1).Add(q[5], q[8])
	// 2*p[4] + 3*p[7] + 4*p[9] = 2*(p[4]-p[9]) + q[7].
	q[4].Sub(p[4], p[9]).Lsh(q[4], 1).Add(q[4], q[7])
	return q
}

// In-place Taylor shift of a short polynomial with ascending coefficients.
// Applying it to fixed x powers translates t. Applying it to each fixed
// total degree then substitutes t+u*x for t.
func shiftCI(tmp, delta *big.Int, p ...*big.Int) {
	for i := len(p) - 2; i >= 0; i-- {
		for j := i; j+1 < len(p); j++ {
			if p[j+1].Sign() != 0 {
				tmp.Mul(p[j+1], delta)
				p[j].Add(p[j], tmp)
			}
		}
	}
}

// The four prefix weights for Q, scaled by 12, are 12y, 6y(y-1),
// (4y-2)y(y-1), and 3y²(y-1)². Reuse moments between rows.
func (w *workCI) prefixCI(q [10]*big.Int, u, r *big.Int) {
	w.less.Sub(r, big.NewInt(1))
	w.weightCI(4, u, r)
	w.dotCI(q[:4], 12)
	w.weightCI(3, u, &w.less)
	w.dotCI(q[4:7], 6)
	if q[7].Sign() == 0 && q[8].Sign() == 0 && q[9].Sign() == 0 {
		return
	}
	w.dotCI(q[7:9], -2)
	w.weightCI(2, u, r)
	w.dotCI(q[7:9], 4)
	if q[9].Sign() != 0 {
		w.weightCI(1, u, &w.less)
		w.dotCI(q[9:], 3)
	}
}

func fourthCI(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	ans := new(big.Int)
	if n == 0 {
		return ans
	}
	var v, phase, u, top big.Int
	v.DivMod(b, big.NewInt(d), &phase)
	if n == 1 {
		ans.Set(c[14])
		for _, i := range [...]int{9, 5, 2, 0} {
			ans.Mul(ans, &v).Add(ans, c[i])
		}
		return ans
	}
	s := phase.Int64()
	var w workCI
	var storage [10]big.Int
	q := [10]*big.Int{c[2], c[4], c[7], c[11], c[5], c[8], c[12], c[9], c[13], c[14]}
	first, subtract := true, false
	for {
		// Write y = u*x+v +/- floor((r*x+s)/d), 0 <= r <= d/2.
		slope, r := a/d, a%d
		if r < 0 {
			slope--
			r += d
		}
		reflected := 2*r > d
		if reflected {
			slope++
			r, s = d-r, d-1-s
		}
		u.SetInt64(slope)

		// h is the highest residual level. The numerator needs 100 bits,
		// but its quotient is less than n, so Div64's high word is < d.
		hi, lo := bits.Mul64(uint64(r), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(s), 0)
		height, _ := bits.Div64(hi+carry, lo, uint64(d))
		h := int64(height)
		top.SetInt64(h)
		if reflected {
			top.Sub(&v, &top)
		} else {
			top.Add(&v, &top)
		}

		w.powersCI(n)
		if first {
			w.dotCI([]*big.Int{c[0], c[1], c[3], c[6], c[10]}, 1)
			end := len(q)
			for end > 0 && q[end-1].Sign() == 0 {
				end--
			}
			if end == 0 {
				return ans.Set(&w.edge)
			}
			// Evaluate the original unscaled polynomial at y=u*x+top.
			offset := 0
			for size := 4; offset < end; size-- {
				w.weightCI(size, &u, &top)
				w.dotCI(q[offset:offset+size], 1)
				offset += size
			}
			if h == 0 {
				return ans.Set(&w.edge)
			}
			ans.Mul(&w.edge, big.NewInt(12))
			q = differenceCI(q, &storage)
			first = false
		} else {
			w.prefixCI(q, &u, &top)
			if subtract {
				ans.Sub(ans, &w.edge)
			} else {
				ans.Add(ans, &w.edge)
			}
			if h == 0 {
				break
			}
		}

		// At level t<h the columns missing from the top edge are
		// 0 <= x < floor((d*t+d-s+r-1)/r). Subtract Q(x,u*x+v+t)
		// on this prefix. A reflected step instead adds Q(x,u*x+v-1-t).
		if reflected {
			v.Sub(&v, big.NewInt(1))
		} else {
			subtract = !subtract
		}
		if v.Sign() != 0 {
			shiftCI(&w.tmp, &v, q[0], q[4], q[7], q[9])
			shiftCI(&w.tmp, &v, q[1], q[5], q[8])
			shiftCI(&w.tmp, &v, q[2], q[6])
		}
		if slope != 0 {
			shiftCI(&w.tmp, &u, q[1], q[4])
			shiftCI(&w.tmp, &u, q[2], q[5], q[7])
			shiftCI(&w.tmp, &u, q[3], q[6], q[8], q[9])
		}
		offset := d - s + r - 1
		if h == 1 {
			// Only t=0 remains, so the first row gives the entire
			// correction without any more changes of coordinates.
			w.powersCI(offset / r)
			w.dotCI(q[:4], 12)
			if subtract {
				ans.Sub(ans, &w.edge)
			} else {
				ans.Add(ans, &w.edge)
			}
			break
		}
		if reflected {
			for _, i := range [...]int{4, 5, 6, 9} {
				q[i].Neg(q[i])
			}
		}
		// Swap x and t by permuting pointers to private coefficients.
		q[1], q[4] = q[4], q[1]
		q[2], q[7] = q[7], q[2]
		q[3], q[9] = q[9], q[3]
		q[6], q[8] = q[8], q[6]

		// h>0 implies r>0. The divisor falls by at least a factor of two.
		// The new offset fits int64 since d+r is at most 1.5*10^15.
		v.SetInt64(offset / r)
		s = offset % r
		n, a, d = h, d, r
	}
	return ans.Quo(ans, big.NewInt(12))
}
