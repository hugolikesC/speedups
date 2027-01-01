package main

import (
	"math/big"
	"math/bits"
)

// In a cubic U(x) + V(x)j + W(x)j² + Jj³, each successive row
// is one coefficient shorter. Store U, V, W, J in ascending x order.
// We exchange axes by swapping pointers to private cells.
type rowsG [10]*big.Int

// The affine changes of coordinates preserve the total degree of Q.
func (q *rowsG) degreeG() int {
	switch {
	case q[3].Sign() != 0 || q[6].Sign() != 0 || q[8].Sign() != 0 || q[9].Sign() != 0:
		return 3
	case q[2].Sign() != 0 || q[5].Sign() != 0 || q[7].Sign() != 0:
		return 2
	case q[1].Sign() != 0 || q[4].Sign() != 0:
		return 1
	case q[0].Sign() != 0:
		return 0
	}
	return -1
}

// Reuse the same scratch integers through the Euclidean descent.
type workG struct {
	degree     int
	s          [5]big.Int
	f          [4]big.Int
	t, u, z, k big.Int
}

// Power sums on [0,n). All scalar factors involving n fit in 51 bits.
func (w *workG) momentsG(n int64, order int) {
	s := &w.s
	s[0].SetInt64(n)
	if order <= 0 {
		return
	}
	if n <= 6000 {
		// The largest product is bounded by n^5 < 2^63.
		a := n * (n - 1) / 2
		s[1].SetInt64(a)
		if order >= 2 {
			b := a * (2*n - 1) / 3
			s[2].SetInt64(b)
			s[3].SetInt64(a * a)
			if order == 4 {
				s[4].SetInt64(b * (6*a - 1) / 5)
			}
		}
		return
	}
	s[1].Mul(&s[0], w.t.SetInt64(n-1))
	s[1].Rsh(&s[1], 1)
	if order == 1 {
		return
	}
	s[2].Mul(&s[1], w.t.SetInt64(2*n-1))
	s[2].Quo(&s[2], big.NewInt(3))
	if order >= 3 {
		s[3].Mul(&s[1], &s[1])
	}
	if order == 4 {
		w.t.Mul(&s[1], big.NewInt(6))
		w.t.Sub(&w.t, big.NewInt(1))
		s[4].Mul(&s[2], &w.t)
		s[4].Quo(&s[4], big.NewInt(5))
	}
}

// Integrate the straight edge y=p*x+r. Initially the rows are the
// coefficients of y,y²,y³,y⁴ in P, so use ordinary Horner steps.
// Thereafter the rows are a forward difference Q in j. The primitive
// 12 sum_{j=0}^{y-1} Q(x,j) is
// y [12U + (y-1) (6V + 2W + (y-1) (4W + 3J y))].
// Its part after removing y is cubic in x. Build that cubic in f.
func (w *workG) edgeG(sum *big.Int, q *rowsG, p, r *big.Int, primitive bool) {
	sloped := p.Sign() != 0
	if !sloped && r.Sign() == 0 {
		return
	}
	f := &w.f
	shift := r
	for j := w.degree; j >= 0; j-- {
		first := [...]int{0, 4, 7, 9}[j]
		if primitive {
			w.z.SetInt64(12 / int64(j+1))
			if j == 1 {
				shift = w.k.Sub(r, big.NewInt(1))
			}
		}
		for i := w.degree - j; i >= 0; i-- {
			if i < w.degree-j {
				w.t.Mul(&f[i], shift)
			} else {
				w.t.SetInt64(0)
			}
			if sloped && i > 0 {
				w.u.Mul(&f[i-1], p)
				w.t.Add(&w.t, &w.u)
			}
			if primitive {
				f[i].Mul(q[first+i], &w.z)
				if j == 1 && i < 2 {
					f[i].Add(&f[i], w.u.Lsh(q[7+i], 1))
				}
				f[i].Add(&f[i], &w.t)
			} else {
				f[i].Add(q[first+i], &w.t)
			}
		}
	}
	for i := 0; i <= w.degree; i++ {
		if f[i].Sign() == 0 {
			continue
		}
		w.t.Mul(r, &w.s[i])
		if sloped {
			w.u.Mul(p, &w.s[i+1])
			w.t.Add(&w.t, &w.u)
		}
		sum.Add(sum, w.u.Mul(&f[i], &w.t))
	}
}

// Switch once from the caller's coefficients to private storage for
// Q(x,j) = P(x,j+1)-P(x,j). Caller-owned integers may all alias.
func differenceG(q *rowsG, a *[10]big.Int) {
	for i := 0; i < 3; i++ {
		a[i].Add(q[i], q[4+i])
		a[4+i].Lsh(q[4+i], 1)
	}
	a[3].Set(q[3])
	for i := 0; i < 2; i++ {
		a[7+i].Mul(q[7+i], big.NewInt(3))
		a[4+i].Add(&a[4+i], &a[7+i])
		a[i].Add(&a[i], q[7+i])
	}
	a[0].Add(&a[0], q[9])
	a[9].Lsh(q[9], 2)
	a[4].Add(&a[4], &a[9])
	var six big.Int
	a[7].Add(&a[7], six.Mul(q[9], big.NewInt(6)))
	for i := range q {
		q[i] = &a[i]
	}
}

// Substitute j -> j+k*x^i, i either 0 (translation) or 1 (shear).
// Both cases have the same three Pascal updates. For the shear they
// run from the high-degree end of each row instead of the low end.
func (w *workG) shiftG(q *rowsG, i int, k *big.Int) {
	if k.Sign() == 0 || w.degree == 0 {
		return
	}
	if w.degree == 1 {
		q[i].Add(q[i], w.t.Mul(k, q[4]))
		return
	}
	if w.degree == 2 {
		v := q[4+i]
		w.z.Mul(k, q[7])
		w.t.Add(v, &w.z)
		q[2*i].Add(q[2*i], w.u.Mul(k, &w.t))
		v.Add(v, w.z.Lsh(&w.z, 1))
		q[1].Add(q[1], w.t.Mul(k, q[5-i]))
		return
	}
	u, v, h := q[3*i], q[4+2*i], q[7+i]
	w.z.Mul(k, q[9])
	w.t.Add(h, &w.z)
	w.u.Mul(k, &w.t)
	w.u.Add(&w.u, v)
	u.Add(u, w.k.Mul(k, &w.u))
	w.t.Lsh(&w.t, 1)
	w.t.Add(&w.t, &w.z)
	v.Add(v, w.u.Mul(k, &w.t))
	h.Add(h, &w.z)
	h.Add(h, w.z.Lsh(&w.z, 1))

	u, v, h = q[1+i], q[5], q[8-i]
	w.z.Mul(k, h)
	w.t.Add(v, &w.z)
	u.Add(u, w.u.Mul(k, &w.t))
	v.Add(v, w.z.Lsh(&w.z, 1))

	u = q[2-i]
	u.Add(u, w.t.Mul(k, q[6-2*i]))
}

// Sum one or two residual strips directly before the axis exchange.
func (w *workG) finishG(sum *big.Int, q *rowsG, h, offset, d, a int64) {
	var tail big.Int
	for j := int64(0); j < h; j++ { // h <= 2
		w.momentsG((offset+j*d)/a, w.degree)
		if j == 1 {
			for i := 0; i < 3; i++ {
				q[i].Add(q[i], q[4+i])
			}
			q[0].Add(q[0], q[7])
			q[1].Add(q[1], q[8])
			q[0].Add(q[0], q[9])
		}
		for i := 0; i <= w.degree; i++ {
			tail.Add(&tail, w.t.Mul(q[i], &w.s[i]))
		}
	}
	sum.Add(sum, w.t.Mul(&tail, big.NewInt(12)))
}

func fourthG(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	sum := new(big.Int)
	if n == 0 {
		return sum
	}
	var w workG
	if n == 1 {
		y := w.z.Div(b, big.NewInt(d))
		sum.Set(c[14])
		for _, i := range [...]int{9, 5, 2, 0} {
			sum.Add(c[i], w.t.Mul(sum, y))
		}
		return sum
	}
	q := rowsG{c[2], c[4], c[7], c[11], c[5], c[8], c[12], c[9], c[13], c[14]}
	w.degree = q.degreeG()
	base := [...]int{0, 1, 3, 6, 10}
	topBase := 4
	for topBase > 0 && c[base[topBase]].Sign() == 0 {
		topBase--
	}
	var cells [10]big.Int
	var slope, v, r, rem big.Int
	var offset int64
	primitive, negative := false, false
	for {
		// Use the nearest integer slope p. Then y = p*x+v +/- z
		// with z = floor((a0*x+b0)/d), 0 <= a0 <= d/2, 0 <= b0 < d.
		p, a0 := a/d, a%d
		if a0 < 0 {
			p--
			a0 += d
		}
		var b0 int64
		if !primitive && !b.IsInt64() {
			v.DivMod(b, big.NewInt(d), &rem)
			b0 = rem.Int64()
		} else {
			if !primitive {
				offset = b.Int64()
			}
			whole := offset / d
			b0 = offset % d
			if b0 < 0 {
				// A nonzero remainder implies d >= 2, so decrement is safe.
				whole--
				b0 += d
			}
			v.SetInt64(whole)
		}
		reverse := 2*a0 > d
		if reverse {
			p++
			a0 = d - a0
			b0 = d - 1 - b0
		}
		slope.SetInt64(p)
		// The numerator can use 100 bits, but the quotient is at
		// most n/2. In particular the high word is less than d.
		hi, lo := bits.Mul64(uint64(a0), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(b0), 0)
		var h int64
		if hi+carry == 0 {
			h = int64(lo / uint64(d))
		} else {
			top, _ := bits.Div64(hi+carry, lo, uint64(d))
			h = int64(top)
		}
		if reverse {
			r.Sub(&v, w.t.SetInt64(h))
		} else {
			r.Add(&v, w.t.SetInt64(h))
		}
		order := w.degree
		if p != 0 {
			order++
		}
		if !primitive && order < topBase {
			order = topBase
		}
		w.momentsG(n, order)
		if !primitive {
			// Pay P(x,0) once. All later primitives vanish at zero.
			for i, k := range base[:topBase+1] {
				if c[k].Sign() != 0 {
					sum.Add(sum, w.t.Mul(c[k], &w.s[i]))
				}
			}
			if w.degree < 0 {
				return sum
			}
		}
		w.edgeG(sum, &q, &slope, &r, primitive)
		if h == 0 {
			break
		}
		if !primitive {
			differenceG(&q, &cells)
			sum.Mul(sum, big.NewInt(12))
			primitive = true
		}

		// On strip j<h subtract Q(x,p*x+v+j) for all x with z<=j.
		// A reversed edge adds Q(x,p*x+v-1-j) on the same prefix.
		// Track the accumulated sign instead of negating every row.
		if reverse {
			v.Sub(&v, big.NewInt(1))
		} else {
			sum.Neg(sum)
			negative = !negative
		}
		w.shiftG(&q, 0, &v)
		w.shiftG(&q, 1, &slope)
		if reverse {
			for _, i := range [...]int{4, 5, 6, 9} {
				q[i].Neg(q[i])
			}
		}

		// Prefix length floor((d*j+offset)/a0). Offset <= 1.5*d
		// and a0>0. Each further step at least halves the divisor.
		offset = d - b0 + a0 - 1
		if h <= 2 {
			w.finishG(sum, &q, h, offset, d, a0)
			break
		}
		q[1], q[4] = q[4], q[1]
		q[2], q[7] = q[7], q[2]
		q[3], q[9] = q[9], q[3]
		q[6], q[8] = q[8], q[6]
		n, a, d = h, d, a0
	}
	if negative {
		sum.Neg(sum)
	}
	if primitive {
		sum.Quo(sum, big.NewInt(12))
	}
	return sum
}
