package main

import (
	"math/big"
	"math/bits"
)

// The working polynomial excludes pure powers of x. Multiply by 24 and
// use binomial coefficients within each homogeneous row (twice those
// coefficients in degree three). The rows, from y through y^4, are
// A; 2B,E; 6C,6F,2H; 4D,6G,4I,J. After a forward difference followed
// by a power sum the same representation has integral coefficients.
type termsAS struct {
	A, B, C, D, E, F, G, H, I, J big.Int
}

// All arithmetic buffers belong to this call. The powers are the sums
// of x^k below the current length. Scratch values are reused between
// shear, horizontal evaluation and strip subtraction.
type workAS struct {
	powers  [5]big.Int
	scratch [7]big.Int
}

func powersAS(w *workAS, n int64, fourth bool) {
	s := &w.powers
	tmp, k := &w.scratch[0], &w.scratch[1]
	s[0].SetInt64(n)
	s[1].Mul(&s[0], k.SetInt64(n-1))
	s[1].Rsh(&s[1], 1)
	s[2].Mul(&s[1], k.SetInt64(2*n-1))
	s[2].Quo(&s[2], k.SetInt64(3))
	s[3].Mul(&s[1], &s[1])
	if fourth {
		tmp.Mul(&s[1], k.SetInt64(6))
		tmp.Sub(tmp, k.SetInt64(1))
		s[4].Mul(&s[2], tmp)
		s[4].Quo(&s[4], k.SetInt64(5))
	}
}

func addProductAS(out, x, y, tmp *big.Int) {
	if x.Sign() != 0 && y.Sign() != 0 {
		out.Add(out, tmp.Mul(x, y))
	}
}

// Replace y by u*x+y, summing the pure x terms immediately. A sweep
// from left to right adds u times the next entry to each entry. Shorten
// the row by one after each sweep. Pascal's identity gives exactly the
// translated coefficients. The omitted x-only entry would gain u times
// the current first entry at each sweep, including the final singleton.
func shearAS(w *workAS, p *termsAS, u int64, answer *big.Int) {
	rows := [4][4]*big.Int{
		{&p.A}, {&p.B, &p.E}, {&p.C, &p.F, &p.H}, {&p.D, &p.G, &p.I, &p.J},
	}
	val, sum, temp, factor := &w.scratch[0], &w.scratch[1], &w.scratch[2], &w.scratch[3]
	factor.SetInt64(u)
	sum.SetInt64(0)
	for i := 0; i < 4; i++ {
		row := &rows[i]
		val.Set(row[0])
		for end := i; end > 0; end-- {
			for j := 0; j < end; j++ {
				addProductAS(row[j], row[j+1], factor, temp)
			}
			val.Add(val, row[0])
		}
		if i == 2 {
			val.Lsh(val, 1)
		}
		addProductAS(sum, val, &w.powers[i+1], temp)
	}
	addProductAS(answer, sum, factor, temp)
}

// Evaluate the sheared polynomial at the horizontal top edge y=r.
func horizontalAS(w *workAS, p *termsAS, r, answer *big.Int) {
	val, sum, temp, factor := &w.scratch[0], &w.scratch[1], &w.scratch[2], &w.scratch[3]
	s := &w.powers
	val.Mul(r, &p.J)
	val.Add(val, temp.Lsh(&p.H, 1))
	val.Mul(r, val).Add(val, &p.E)
	val.Mul(r, val).Add(val, &p.A)
	sum.Mul(&s[0], val)

	val.Mul(r, &p.I).Lsh(val, 1)
	val.Add(val, temp.Mul(&p.F, factor.SetInt64(3)))
	val.Mul(r, val).Add(val, &p.B)
	val.Lsh(val, 1)
	addProductAS(sum, val, &s[1], temp)
	val.Mul(r, &p.G).Add(val, &p.C)
	val.Mul(val, factor.SetInt64(6))
	addProductAS(sum, val, &s[2], temp)
	val.Lsh(&p.D, 2)
	addProductAS(sum, val, &s[3], temp)
	addProductAS(answer, sum, r, temp)
}

// Form the forward difference P(x,v+z+1)-P(x,v+z) in place. Its
// rows by z-power are (A,2B,6C,4D), (2E,12F,12G), (6H,12I), (4J),
// each in ascending powers of x. For one strip only z=0 is needed.
func differenceAS(w *workAS, p *termsAS, v *big.Int, single bool) {
	t, threeT, pairs, six := &w.scratch[0], &w.scratch[1], &w.scratch[2], &w.scratch[3]
	tmp, k := &w.scratch[4], &w.scratch[5]
	t.Lsh(v, 1).Add(t, k.SetInt64(1))
	threeT.Mul(t, k.SetInt64(3))
	pairs.Add(v, k.SetInt64(1)).Mul(pairs, v)
	six.Mul(pairs, k.SetInt64(6)).Add(six, k.SetInt64(2))
	pairs.Lsh(pairs, 1).Add(pairs, k.SetInt64(1))

	tmp.Mul(pairs, &p.J).Add(tmp, &p.E)
	p.A.Add(&p.A, tmp.Mul(tmp, t))
	addProductAS(&p.A, six, &p.H, tmp)
	addProductAS(&p.B, threeT, &p.F, tmp)
	addProductAS(&p.B, six, &p.I, tmp)
	addProductAS(&p.C, t, &p.G, tmp)
	if !single {
		addProductAS(&p.E, threeT, &p.H, tmp)
		addProductAS(&p.E, six, &p.J, tmp)
		addProductAS(&p.F, t, &p.I, tmp)
		addProductAS(&p.H, t, &p.J, tmp)
	}
}

// Integrate the difference over 0 <= x < L and negate. The power
// sums of 1,x,x²,x³ in L have no constant term. Collecting by (z,L)
// restores our binomial rows for the smaller problem.
func exchangeAS(p, q *termsAS, k *big.Int) {
	k.SetInt64(3)
	q.A.Sub(&p.B, &p.C).Sub(&q.A, &p.A)
	q.B.Mul(k, &p.F).Sub(&q.B, &p.G).Sub(&q.B, &p.E)
	q.C.Sub(&p.I, &p.H)
	q.D.Neg(&p.J)
	q.E.Mul(k, &p.C).Sub(&q.E, &p.B).Sub(&q.E, &p.D)
	q.F.Sub(&p.G, &p.F)
	q.G.Neg(&p.I)
	q.H.Sub(&p.D, &p.C)
	q.I.Neg(&p.G)
	q.J.Neg(&p.D)
}

func lastAS(w *workAS, p *termsAS, length int64, answer *big.Int) {
	l, pairs, val, tmp := &w.scratch[0], &w.scratch[1], &w.scratch[2], &w.scratch[3]
	l.SetInt64(length)
	pairs.Mul(l, tmp.SetInt64(length-1))
	val.Mul(&p.C, tmp.SetInt64(2*length-1)).Add(val, &p.B)
	addProductAS(val, &p.D, pairs, tmp)
	val.Mul(val, pairs)
	addProductAS(val, &p.A, l, tmp)
	answer.Sub(answer, val)
}

// a and b here are reduced residues. The numerator can require 100 bits,
// but its quotient is below n, so the high limb is strictly less than d.
func heightAS(n, a, b, d int64) int64 {
	hi, lo := bits.Mul64(uint64(a), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	h, _ := bits.Div64(hi+carry, lo, uint64(d))
	return int64(h)
}

// A straight schedule y=u*x+v needs no scaling or strip coefficients.
// Use polynomial Horner substitution for the cubic multiplying y, then
// weight its coefficients with sums of x^i*y.
func affineAS(w *workAS, c *[15]*big.Int, u int64, v, answer *big.Int) {
	if u == 0 && v.Sign() == 0 {
		return
	}
	f := &w.scratch
	t, r, slope := &f[4], &f[5], f[6].SetInt64(u)
	f[0].Set(c[14])
	for i, row := range [3][4]int{{9, 13}, {5, 8, 12}, {2, 4, 7, 11}} {
		// Descending order preserves each next lower coefficient.
		f[i+1].Set(c[row[i+1]])
		addProductAS(&f[i+1], &f[i], slope, t)
		for j := i; j >= 0; j-- {
			f[j].Mul(&f[j], v).Add(&f[j], c[row[j]])
			if j > 0 {
				addProductAS(&f[j], &f[j-1], slope, t)
			}
		}
	}
	for i := 0; i < 4; i++ {
		if f[i].Sign() != 0 {
			r.Mul(&w.powers[i], v)
			addProductAS(r, &w.powers[i+1], slope, t)
			addProductAS(answer, &f[i], r, t)
		}
	}
}

func fourthAS(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	answer := new(big.Int)
	if n == 0 {
		return answer
	}
	var v, k big.Int
	var rem int64
	if b.IsInt64() {
		quo := b.Int64() / d
		rem = b.Int64() % d
		if rem < 0 {
			quo--
			rem += d
		}
		v.SetInt64(quo)
	} else {
		var residue big.Int
		v.DivMod(b, k.SetInt64(d), &residue)
		rem = residue.Int64()
	}
	if n <= 3 {
		// Horner at x=0, then x=1 and x=2 if needed. Here the
		// additional numerator rem+a*x is within 3*10^15.
		answer.Set(c[14])
		for _, i := range [...]int{9, 5, 2, 0} {
			answer.Mul(answer, &v).Add(answer, c[i])
		}
		var y, coeff, value big.Int
		k.SetInt64(d)
		for x := int64(1); x < n; x++ {
			y.SetInt64(rem+a*x).Div(&y, &k).Add(&y, &v)
			value.Set(c[14])
			for i, row := range [4][5]int{{9, 13}, {5, 8, 12}, {2, 4, 7, 11}, {0, 1, 3, 6, 10}} {
				coeff.Set(c[row[i+1]])
				for j := i; j >= 0; j-- {
					if x == 2 {
						coeff.Lsh(&coeff, 1)
					}
					coeff.Add(&coeff, c[row[j]])
				}
				value.Mul(&value, &y).Add(&value, &coeff)
			}
			answer.Add(answer, &value)
		}
		return answer
	}
	var w workAS
	var pair [2]termsAS
	p, q := &pair[0], &pair[1]
	first := true
	for {
		u := a / d
		a %= d
		if a < 0 {
			a += d
			u--
		}
		reflected := 2*a > d
		if reflected {
			// y = u*x+v minus a positive residual, since
			// -floor(z/d)=floor((d-1-z)/d). This halves d or better.
			a, rem, u = d-a, d-1-rem, u+1
		}
		h := heightAS(n, a, rem, d)
		powersAS(&w, n, u != 0 || (first && c[10].Sign() != 0))
		if first {
			for i, index := range [...]int{0, 1, 3, 6, 10} {
				addProductAS(answer, c[index], &w.powers[i], &w.scratch[0])
			}
			if h == 0 {
				affineAS(&w, &c, u, &v, answer)
				return answer
			}
			fields := [10]*big.Int{&p.A, &p.B, &p.C, &p.D, &p.E, &p.F, &p.G, &p.H, &p.I, &p.J}
			scale := [...]int64{24, 12, 4, 6, 24, 4, 4, 12, 6, 24}
			active := false
			for i, index := range [...]int{2, 4, 7, 11, 5, 8, 12, 9, 13, 14} {
				if c[index].Sign() != 0 {
					fields[i].Mul(c[index], k.SetInt64(scale[i]))
					active = true
				}
			}
			if !active {
				return answer
			}
			answer.Mul(answer, k.SetInt64(24))
			first = false
		}
		if reflected {
			// Substitute -y to restore a nondecreasing residual.
			u = -u
			v.Neg(&v)
			for _, odd := range [...]*big.Int{&p.A, &p.B, &p.C, &p.D, &p.H, &p.I} {
				odd.Neg(odd)
			}
		}
		if u != 0 {
			shearAS(&w, p, u, answer)
		}
		top := &w.scratch[6]
		top.Add(&v, k.SetInt64(h))
		if top.Sign() != 0 {
			horizontalAS(&w, p, top, answer)
		}
		if h == 0 {
			break
		}

		// The increments above v+z are missing exactly on a prefix
		// of length floor((d*z+offset)/a) for 0 <= z < h. Here a>0.
		// The offset and doubled residues stay below 2*10^15.
		offset := d - rem + a - 1
		differenceAS(&w, p, &v, h == 1)
		if h <= 2 {
			lastAS(&w, p, offset/a, answer)
			if h == 2 {
				// Evaluate the remaining difference at z=1 directly.
				// offset+d < 3*10^15, and both lengths are at most n.
				tmp := &w.scratch[4]
				p.A.Add(&p.A, tmp.Lsh(&p.E, 1))
				p.A.Add(&p.A, tmp.Lsh(&p.J, 2))
				six := k.SetInt64(6)
				p.A.Add(&p.A, tmp.Mul(&p.H, six))
				tmp.Add(&p.F, &p.I)
				p.B.Add(&p.B, tmp.Mul(tmp, six))
				p.C.Add(&p.C, tmp.Lsh(&p.G, 1))
				lastAS(&w, p, (offset+d)/a, answer)
			}
			break
		}
		exchangeAS(p, q, &k)
		p, q = q, p
		n, a, d = h, d, a
		rem = offset % d
		v.SetInt64(offset / d)
	}
	return answer.Quo(answer, k.SetInt64(24))
}
