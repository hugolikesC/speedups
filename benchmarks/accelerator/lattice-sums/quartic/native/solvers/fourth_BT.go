package main

import (
	"math/big"
	"math/bits"
)

// Store sums of x^i in m. Multiplication by u*x+v transforms adjacent
// moments, so the same small array also integrates every sloping edge.
type workBT struct {
	answer          *big.Int
	m               [5]big.Int
	half            [3]big.Int
	prod, tmp, prev big.Int
}

func (w *workBT) addBT(dst, a, b *big.Int) {
	if a.Sign() != 0 && b.Sign() != 0 {
		dst.Add(dst, w.prod.Mul(a, b))
	}
}

func (w *workBT) powersBT(n int64, degree int) {
	m := &w.m
	m[0].SetInt64(n)
	if degree == 0 {
		return
	}
	t := m[1].Mul(&m[0], big.NewInt(n-1))
	t.Rsh(t, 1)
	if degree == 1 {
		return
	}
	m[2].Mul(t, big.NewInt(2*n-1))
	m[2].Quo(&m[2], big.NewInt(3))
	if degree == 2 {
		return
	}
	m[3].Mul(t, t)
	if degree == 4 {
		w.tmp.Mul(t, big.NewInt(6))
		w.tmp.Sub(&w.tmp, big.NewInt(1))
		m[4].Mul(&m[2], &w.tmp)
		m[4].Quo(&m[4], big.NewInt(5))
	}
}

func (w *workBT) timesBT(k int, u, v *big.Int) {
	for i := 0; i < k; i++ {
		p := &w.m[i]
		p.Mul(p, v)
		w.addBT(p, u, &w.m[i+1])
	}
}

func (w *workBT) dotBT(row []*big.Int) {
	for i, c := range row {
		w.addBT(w.answer, c, &w.m[i])
	}
}

// Rows (4,3,2,1) give ascending powers of x. Initially they multiply
// Y,Y^2,Y^3,Y^4 in the original polynomial. After an axis exchange
// they multiply the sums of 1,j,j^2,j^3 over 0 <= j < Y. These signed
// polynomial primitives are exact at negative integers as well.
func (w *workBT) topBT(row *[10]*big.Int, u, v *big.Int, first bool, degree int) {
	if u.Sign() == 0 && v.Sign() == 0 {
		return
	}
	w.timesBT(degree, u, v)
	w.dotBT(row[:degree])
	if degree == 1 {
		return
	}
	if first {
		w.timesBT(degree-1, u, v)
		w.dotBT(row[4 : degree+3])
		if degree >= 3 {
			w.timesBT(degree-2, u, v)
			w.dotBT(row[7 : degree+5])
		}
		if degree == 4 {
			w.timesBT(1, u, v)
			w.dotBT(row[9:])
		}
		return
	}

	// E = Y(Y-1). First powers sum to E/2, squares to (YE-E/2)/3
	// and cubes to E^2/4. All divisions below are exact.
	w.prev.Sub(v, big.NewInt(1))
	w.timesBT(degree-1, u, &w.prev)
	for i := 0; i < degree-1; i++ {
		w.half[i].Rsh(&w.m[i], 1)
		w.addBT(w.answer, row[i+4], &w.half[i])
	}
	if degree == 2 {
		return
	}
	w.timesBT(degree-2, u, v)
	for i := 0; i < degree-2; i++ {
		w.tmp.Sub(&w.m[i], &w.half[i])
		w.tmp.Quo(&w.tmp, big.NewInt(3))
		w.addBT(w.answer, row[i+7], &w.tmp)
	}
	if degree == 3 {
		return
	}
	w.timesBT(1, u, &w.prev)
	w.m[0].Rsh(&w.m[0], 2)
	w.addBT(w.answer, row[9], &w.m[0])
}

// Replace the copied rows of P by the cubic R(x,j)=P(x,j+1)-P(x,j).
func differenceBT(p *[10]*big.Int) {
	p[0].Add(p[0], p[4]).Add(p[0], p[7]).Add(p[0], p[9])
	p[1].Add(p[1], p[5]).Add(p[1], p[8])
	p[2].Add(p[2], p[6])
	for i := 4; i <= 6; i++ {
		p[i].Lsh(p[i], 1)
	}
	p[7].Mul(p[7], big.NewInt(3))
	p[8].Mul(p[8], big.NewInt(3))
	p[4].Add(p[4], p[7])
	p[5].Add(p[5], p[8])
	var t big.Int
	p[7].Add(p[7], t.Mul(p[9], big.NewInt(6)))
	p[9].Lsh(p[9], 2)
	p[4].Add(p[4], p[9])
}

// Translate three polynomial rows (a,b,c,d), (e,f,g), (h,i) by k.
// Group by x degree for a constant shift in j, or by total degree
// for a shear j <- j+k*x. Repeated additions give Pascal coefficients.
func (w *workBT) shiftBT(k, a, b, c, d, e, f, g, h, i *big.Int) {
	if k.Sign() == 0 {
		return
	}
	t := w.tmp.Mul(k, d)
	c.Add(c, t)
	w.addBT(b, k, c)
	w.addBT(a, k, b)
	c.Add(c, t)
	w.addBT(b, k, c)
	c.Add(c, t)
	t.Mul(k, g)
	f.Add(f, t)
	w.addBT(e, k, f)
	f.Add(f, t)
	w.addBT(h, k, i)
}

// At most three points. Horner evaluation here only multiplies by
// the ordinate and by x in {0,1,2}.
func tinyBT(n, a int64, b *big.Int, d int64, c *[15]*big.Int) *big.Int {
	ans := new(big.Int)
	var num, y, value, row big.Int
	num.Set(b)
	for x := int64(0); x < n; x++ {
		y.Div(&num, big.NewInt(d))
		value.Set(c[14])
		for j := 3; j >= 0; j-- {
			if x == 0 {
				row.Set(c[j*(j+1)/2+j])
			} else {
				row.Set(c[10+j])
				for deg := 3; deg >= j; deg-- {
					if x == 2 {
						row.Lsh(&row, 1)
					}
					row.Add(&row, c[deg*(deg+1)/2+j])
				}
			}
			value.Mul(&value, &y).Add(&value, &row)
		}
		ans.Add(ans, &value)
		num.Add(&num, big.NewInt(a))
	}
	return ans
}

// The y-dependent part has a fixed degree bound. Differences reduce
// it by one and subsequent affine changes of axes cannot increase it.
func degreeBT(p *[10]*big.Int) int {
	if p[3].Sign() != 0 || p[6].Sign() != 0 || p[8].Sign() != 0 || p[9].Sign() != 0 {
		return 4
	}
	if p[2].Sign() != 0 || p[5].Sign() != 0 || p[7].Sign() != 0 {
		return 3
	}
	if p[1].Sign() != 0 || p[4].Sign() != 0 {
		return 2
	}
	if p[0].Sign() != 0 {
		return 1
	}
	return 0
}

// A constant difference needs only the total number of missing points.
// Each length is <= 10^15, also after swapping the axes, so even its
// affine part (n-1)*q+v fits. Twice the area is below 2^101.
func stripsBT(n, a, b, d uint64) *big.Int {
	var high, low, carry uint64
	for n > 0 {
		q, v := a/d, b/d
		a, b = a%d, b%d
		x, y := bits.Mul64(n, (n-1)*q+2*v)
		low, carry = bits.Add64(low, y, 0)
		high += x + carry
		// Reverse the residual levels. With a*n+b=d*h+r, their
		// lengths are floor((d*j+r)/a) for j=0..h-1. If a=0, h=0.
		x, y = bits.Mul64(a, n)
		y, carry = bits.Add64(y, b, 0)
		n, b = bits.Div64(x+carry, y, d)
		a, d = d, a
	}
	z := new(big.Int).SetUint64(high)
	var tail big.Int
	z.Lsh(z, 64).Add(z, tail.SetUint64(low))
	return z.Rsh(z, 1)
}

// fourthBT integrates signed affine floors by swapping column prefixes
// and row prefixes. After the first strip only the cubic forward
// difference is needed, with no growing denominator or recursion stack.
func fourthBT(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if n <= 3 {
		return tinyBT(n, a, b, d, &c)
	}
	w := workBT{answer: new(big.Int)}
	p := [10]*big.Int{c[2], c[4], c[7], c[11], c[5], c[8], c[12], c[9], c[13], c[14]}
	pure := [5]*big.Int{c[0], c[1], c[3], c[6], c[10]}
	degree := degreeBT(&p)
	high := 4
	for high > 0 && pure[high].Sign() == 0 {
		high--
	}
	if degree == 0 {
		w.powersBT(n, high)
		w.dotBT(pure[:high+1])
		return w.answer
	}
	var storage [10]big.Int
	var v, rem, u, top big.Int
	v.DivMod(b, big.NewInt(d), &rem)
	r := rem.Int64()
	first := true
	for {
		// y = u*x+v +/- t, t=floor((a0*x+r)/d), 0 <= a0 <= d/2.
		slope, a0 := a/d, a%d
		if a0 < 0 {
			slope--
			a0 += d
		}
		reverse := 2*a0 > d
		if reverse {
			slope++
			a0, r = d-a0, d-1-r
		}
		u.SetInt64(slope)
		// The product needs 100 bits. The quotient is below n, so
		// the high limb is strictly smaller than d.
		hi, lo := bits.Mul64(uint64(a0), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(r), 0)
		height, _ := bits.Div64(hi+carry, lo, uint64(d))
		h := int64(height)
		if reverse {
			top.Sub(&v, big.NewInt(h))
		} else {
			top.Add(&v, big.NewInt(h))
		}
		needed := degree
		if slope == 0 {
			needed--
		}
		if first && high > needed {
			needed = high
		}
		w.powersBT(n, needed)
		if first {
			w.dotBT(pure[:high+1])
		}
		w.topBT(&p, &u, &top, first, degree)
		if h == 0 {
			return w.answer
		}

		offset := d - r + a0 - 1
		if degree == 1 {
			area := stripsBT(uint64(h), uint64(d), uint64(offset), uint64(a0))
			if !reverse {
				area.Neg(area)
			}
			w.addBT(w.answer, p[0], area)
			return w.answer
		}
		if first {
			for i, src := range p {
				p[i] = storage[i].Set(src)
			}
			differenceBT(&p)
			first = false
		}
		// Starting from t=h, correct the prefix t(x)<=z for every
		// 0<=z<h. Its cost is -R(x,u*x+v+z), or +R(x,u*x+v-1-z)
		// for a reflected residual.
		if reverse {
			v.Sub(&v, big.NewInt(1))
		}
		if degree == 2 {
			w.addBT(p[0], &v, p[4])
			w.addBT(p[1], &u, p[4])
		} else if degree >= 3 {
			w.shiftBT(&v, p[0], p[4], p[7], p[9], p[1], p[5], p[8], p[2], p[6])
			w.shiftBT(&u, p[3], p[6], p[8], p[9], p[2], p[5], p[7], p[1], p[4])
		}
		for i, t := range p {
			if !reverse || (4 <= i && i <= 6) || i == 9 {
				t.Neg(t)
			}
		}

		// Prefix length is floor((d*z+offset)/a0). The offset and
		// offset+d are at most 2.5*10^15, even before division.
		if h <= 2 {
			w.powersBT(offset/a0, degree-1)
			w.dotBT(p[:degree])
			if h == 2 {
				p[0].Add(p[0], p[4]).Add(p[0], p[7]).Add(p[0], p[9])
				p[1].Add(p[1], p[5]).Add(p[1], p[8])
				p[2].Add(p[2], p[6])
				w.powersBT((offset+d)/a0, degree-1)
				w.dotBT(p[:degree])
			}
			return w.answer
		}

		// Exchange axes by swapping pointers to private coefficients.
		// Each new divisor a0 is positive and at most half of d.
		p[1], p[4] = p[4], p[1]
		p[2], p[7] = p[7], p[2]
		p[3], p[9] = p[9], p[3]
		p[6], p[8] = p[8], p[6]
		n, a, d = h, d, a0
		v.SetInt64(offset / d)
		r = offset % d
	}
}
