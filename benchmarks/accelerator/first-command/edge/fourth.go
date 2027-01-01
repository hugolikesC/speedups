package edge

import (
	"math/big"
	"math/bits"
)

// After the first edge, store the forward difference in the second
// variable. Every new difference is just the old cubic under an affine
// change of variables. Only evaluation of its primitive needs a scale.
type workCJ struct {
	q                                            [5]big.Int
	product, extra, edge, pairs, squares, fourth big.Int
}

func (w *workCJ) addCJ(z, x, k *big.Int) {
	if x.Sign() != 0 && k.Sign() != 0 {
		z.Add(z, w.product.Mul(x, k))
	}
}

// Multiply the polynomial in q by u*x+r, from high powers to low.
func (w *workCJ) linearCJ(degree int, u, r *big.Int) {
	q := &w.q
	// An integral edge through the origin just shifts the coefficients.
	if r.Sign() == 0 {
		for i := degree; i >= 0; i-- {
			q[i+1].Mul(&q[i], u)
		}
		q[0].SetInt64(0)
		return
	}
	if u.Sign() == 0 {
		q[degree+1].SetInt64(0)
		for i := 0; i <= degree; i++ {
			q[i].Mul(&q[i], r)
		}
		return
	}
	q[degree+1].Mul(&q[degree], u)
	for i := degree; i > 0; i-- {
		q[i].Mul(&q[i], r)
		w.addCJ(&q[i], &q[i-1], u)
	}
	q[0].Mul(&q[0], r)
}

// p represents A(x)+y*B(x)+y^2*C(x)+y^3*J, in groups of 4,3,2,1.
// Put this cubic evaluated at y=u*x+r in q.
func (w *workCJ) cubicCJ(p *[10]*big.Int, u, r *big.Int) {
	w.q[0].Set(p[9])
	for degree, start := range [3]int{7, 4, 0} {
		w.linearCJ(degree, u, r)
		for i := 0; i <= degree+1; i++ {
			w.q[i].Add(&w.q[i], p[start+i])
		}
	}
}

// Sum the cubic from 0 to y-1, also valid as a signed sum for y<0.
// 12 times this primitive equals
// y*(12A+(y-1)*(6B-2C+y*(4C+3*(y-1)*J))).
func (w *workCJ) primitiveCJ(p *[10]*big.Int, u, r *big.Int) {
	q := &w.q
	m := w.extra.Sub(r, big.NewInt(1))
	q[0].Mul(p[9], big.NewInt(3))
	w.linearCJ(0, u, m)
	for i := 0; i < 2; i++ {
		w.addCJ(&q[i], p[7+i], big.NewInt(4))
	}
	w.linearCJ(1, u, r)
	for i := 0; i < 3; i++ {
		w.addCJ(&q[i], p[4+i], big.NewInt(6))
		if i < 2 {
			w.addCJ(&q[i], p[7+i], big.NewInt(-2))
		}
	}
	w.linearCJ(2, u, m)
	for i := 0; i < 4; i++ {
		w.addCJ(&q[i], p[i], big.NewInt(12))
	}
	w.linearCJ(3, u, r)
}

// Accumulate a signed edge using exact power sums of 0 through n-1.
func (w *workCJ) sumCJ(answer *big.Int, n int64, degree int, negative bool) {
	q := &w.q
	for degree > 0 && q[degree].Sign() == 0 {
		degree--
	}
	z := w.edge.Mul(&q[0], big.NewInt(n))
	if degree > 0 && n > 1 {
		t := w.pairs.Mul(big.NewInt(n), big.NewInt(n-1))
		t.Rsh(t, 1)
		w.addCJ(z, &q[1], t)
		if degree >= 2 && (q[2].Sign() != 0 || degree == 4) {
			s := w.squares.Mul(t, big.NewInt(2*n-1))
			s.Quo(s, big.NewInt(3))
			w.addCJ(z, &q[2], s)
			if degree == 4 {
				v := w.extra.Mul(t, big.NewInt(6))
				v.Sub(v, big.NewInt(1))
				// Distinct scratch for the full-width product avoids
				// aliasing its inputs as their storage grows.
				s4 := w.fourth.Mul(v, s)
				s4.Quo(s4, big.NewInt(5))
				w.addCJ(z, &q[4], s4)
			}
		}
		if degree >= 3 && q[3].Sign() != 0 {
			w.addCJ(z, &q[3], w.extra.Mul(t, t))
		}
	}
	if negative {
		answer.Sub(answer, z)
	} else {
		answer.Add(answer, z)
	}
}

// Initially p holds the factor of y in the input. Store the coefficients
// of P(x,y+1)-P(x,y) in fresh space before any in-place translations.
func (w *workCJ) differenceCJ(p *[10]*big.Int, dst *[10]big.Int) {
	for i := 0; i < 4; i++ {
		dst[i].Set(p[i])
	}
	for i := 0; i < 3; i++ {
		dst[i].Add(&dst[i], p[4+i])
		dst[4+i].Lsh(p[4+i], 1)
	}
	for i := 0; i < 2; i++ {
		dst[i].Add(&dst[i], p[7+i])
		dst[7+i].Mul(p[7+i], big.NewInt(3))
		dst[4+i].Add(&dst[4+i], &dst[7+i])
	}
	dst[9].Lsh(p[9], 2)
	dst[0].Add(&dst[0], p[9])
	dst[4].Add(&dst[4], &dst[9])
	w.addCJ(&dst[7], p[9], big.NewInt(6))
	for i := range dst {
		p[i] = &dst[i]
	}
}

// Translate three coefficient rows of degrees 3, 2 and 1 by k.
// Grouping by x power translates y. Grouping by total degree shears
// y by k*x. Reuse the products of the two highest coefficients.
func (w *workCJ) shiftCJ(k, a, b, c, d, e, f, g, h, i *big.Int) {
	if k.Sign() == 0 {
		return
	}
	t := w.extra.Mul(k, d)
	c.Add(c, t)
	w.addCJ(b, c, k)
	w.addCJ(a, b, k)
	c.Add(c, t)
	w.addCJ(b, c, k)
	c.Add(c, t)
	t.Mul(k, g)
	f.Add(f, t)
	w.addCJ(e, f, k)
	f.Add(f, t)
	w.addCJ(h, i, k)
}

// a and b are nonnegative residues. The quotient is below n, so the
// high word of the numerator is below d even when the product is wide.
func heightCJ(n, a, b, d int64) int64 {
	if a == 0 {
		return 0
	}
	hi, lo := bits.Mul64(uint64(a), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	h, _ := bits.Div64(hi+carry, lo, uint64(d))
	return int64(h)
}

func fourthCJ(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	answer := new(big.Int)
	if n == 0 {
		return answer
	}
	if n == 1 {
		y := new(big.Int).Div(b, big.NewInt(d))
		answer.Set(c[14])
		for _, i := range [4]int{9, 5, 2, 0} {
			answer.Mul(answer, y).Add(answer, c[i])
		}
		return answer
	}

	var w workCJ
	pure := [5]*big.Int{c[0], c[1], c[3], c[6], c[10]}
	p := [10]*big.Int{c[2], c[4], c[7], c[11], c[5], c[8], c[12], c[9], c[13], c[14]}
	active := false
	for _, v := range p {
		if v.Sign() != 0 {
			active = true
			break
		}
	}
	if !active {
		for i, x := range pure {
			w.q[i].Set(x)
		}
		w.sumCJ(answer, n, 4, false)
		return answer
	}

	var storage [10]big.Int
	var slope, v, r big.Int
	var bias int64
	if b.IsInt64() {
		value := b.Int64()
		quot := value / d
		bias = value % d
		if bias < 0 {
			// A nonzero remainder implies d>=2, so decrement is safe.
			quot--
			bias += d
		}
		v.SetInt64(quot)
	} else {
		v.DivMod(b, big.NewInt(d), &r)
		bias = r.Int64()
	}
	first, negative := true, false
	for {
		// y=u*x+v +/- floor((a*x+bias)/d). Reflect a large
		// remainder so the next denominator is at most d/2.
		u := a / d
		a %= d
		if a < 0 {
			u--
			a += d
		}
		reflect := 2*a > d
		if reflect {
			u++
			a, bias = d-a, d-1-bias
		}
		h := heightCJ(n, a, bias, d)
		if h == n-1 {
			// Every residual increment is one.
			if reflect {
				u--
			} else {
				u++
			}
			h = 0
		}
		slope.SetInt64(u)
		if reflect {
			r.Sub(&v, big.NewInt(h))
		} else {
			r.Add(&v, big.NewInt(h))
		}

		if first {
			if u != 0 || r.Sign() != 0 {
				w.cubicCJ(&p, &slope, &r)
				w.linearCJ(3, &slope, &r)
			}
			for i, x := range pure {
				w.q[i].Add(&w.q[i], x)
			}
		} else {
			w.primitiveCJ(&p, &slope, &r)
		}
		w.sumCJ(answer, n, 4, negative)
		if !first && h <= 2 {
			answer.Quo(answer, big.NewInt(12))
		}
		if h == 0 {
			return answer
		}
		if first {
			w.differenceCJ(&p, &storage)
		}

		// The top edge replaced every residual by h. For each level
		// z<h subtract its increment over the prefix x<L(z), where
		// L(z)=floor((d*z+offset)/a). Reflection instead adds the
		// increment at y=u*x+v-1-z. Positive height implies a>0.
		// Since a <= d/2, both offset and offset+d fit in 2.5*10^15.
		offset := d - bias + a - 1
		if reflect {
			v.Sub(&v, big.NewInt(1))
		} else {
			negative = !negative
		}
		if h <= 2 {
			w.cubicCJ(&p, &slope, &v)
			w.sumCJ(answer, offset/a, 3, negative)
			if h == 2 {
				if reflect {
					v.Sub(&v, big.NewInt(1))
				} else {
					v.Add(&v, big.NewInt(1))
				}
				w.cubicCJ(&p, &slope, &v)
				w.sumCJ(answer, (offset+d)/a, 3, negative)
			}
			return answer
		}

		if first {
			answer.Mul(answer, big.NewInt(12))
			first = false
		}
		// Translate, shear, optionally reflect z, then exchange x and z.
		// Swap pointers to owned integers, never copies of their limbs.
		w.shiftCJ(&v, p[0], p[4], p[7], p[9], p[1], p[5], p[8], p[2], p[6])
		w.shiftCJ(&slope, p[3], p[6], p[8], p[9], p[2], p[5], p[7], p[1], p[4])
		if reflect {
			for _, j := range [4]int{4, 5, 6, 9} {
				p[j].Neg(p[j])
			}
		}
		p[1], p[4] = p[4], p[1]
		p[2], p[7] = p[7], p[2]
		p[3], p[9] = p[9], p[3]
		p[6], p[8] = p[8], p[6]
		n, a, d = h, d, a
		v.SetInt64(offset / d)
		bias = offset % d
	}
}

// Sum evaluates a fourth-degree polynomial on a rounded line for the region methods.
func Sum(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	return fourthCJ(n, a, b, d, c)
}
