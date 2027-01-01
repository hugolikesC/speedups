package main

import (
	"math/big"
	"math/bits"
)

// Coefficients of a cubic in x,w arranged as rows of lengths 4,3,2,1
// by increasing w degree. Transposing the axes only swaps pointers to
// private coefficients. The input pointers are never scratch space.
type cubicBH [10]*big.Int

type workBH struct {
	moments         [5]big.Int
	even, odd       [4]big.Int
	tmp, line, prev big.Int
}

func (s *workBH) addProductBH(dst, a, b *big.Int) {
	if a.Sign() != 0 && b.Sign() != 0 {
		dst.Add(dst, s.tmp.Mul(a, b))
	}
}

// Exact power sums for 0 <= x < n. The last moment has degree five
// and is needed only for a nonzero slope or an original pure x^4 term.
func (s *workBH) powersBH(n int64, fourth bool) {
	m := &s.moments
	m[0].SetInt64(n)
	m[1].Mul(&m[0], big.NewInt(n-1))
	m[1].Rsh(&m[1], 1)
	m[2].Mul(&m[1], big.NewInt(2*n-1))
	m[2].Quo(&m[2], big.NewInt(3))
	m[3].Mul(&m[1], &m[1])
	if fourth {
		s.tmp.Mul(&m[1], big.NewInt(6))
		s.tmp.Sub(&s.tmp, big.NewInt(1))
		m[4].Mul(&m[2], &s.tmp)
		m[4].Quo(&m[4], big.NewInt(5))
	}
}

// One Horner step, out = factor*row + (u*x+r)*in.
func (s *workBH) extendBH(out, in *[4]big.Int, row []*big.Int, factor int64, u, r *big.Int) {
	for i, coeff := range row {
		z := &out[i]
		if factor == 1 {
			z.Set(coeff)
		} else {
			z.Mul(coeff, big.NewInt(factor))
		}
		if i != 0 {
			s.addProductBH(z, &in[i-1], u)
		}
		if i+1 < len(row) {
			s.addProductBH(z, &in[i], r)
		}
	}
}

// Initially q is (P(x,y)-P(x,0))/y. Later it represents the forward
// difference Q(x,w) = A(x)+B(x)w+C(x)w²+Dw³ of a new cost. Summing Q
// over 0 <= w < y gives a discrete primitive, valid also for y<0.
// Its twelvefold value is y times
//
//	12A + (y-1)*(6B - 2C + y*(4C + 3D*(y-1))).
//
// Substitute the affine edge y=u*x+r but keep the outer y factored.
func (s *workBH) edgeBH(total *big.Int, q cubicBH, u, r *big.Int, first, subtract bool) {
	if u.Sign() == 0 && r.Sign() == 0 {
		return
	}
	a, b := &s.even, &s.odd
	if first {
		a[0].Set(q[9])
		s.extendBH(b, a, q[7:9], 1, u, r)
		s.extendBH(a, b, q[4:7], 1, u, r)
		s.extendBH(b, a, q[:4], 1, u, r)
	} else {
		prev := s.prev.Sub(r, big.NewInt(1))
		a[0].Mul(q[9], big.NewInt(3))
		s.extendBH(b, a, q[7:9], 4, u, prev)
		s.extendBH(a, b, q[4:7], 6, u, r)
		a[0].Sub(&a[0], s.tmp.Lsh(q[7], 1))
		a[1].Sub(&a[1], s.tmp.Lsh(q[8], 1))
		s.extendBH(b, a, q[:4], 12, u, prev)
	}
	for i := 0; i < 4; i++ {
		if b[i].Sign() == 0 {
			continue
		}
		s.line.Mul(r, &s.moments[i])
		s.addProductBH(&s.line, u, &s.moments[i+1])
		term := s.tmp.Mul(&b[i], &s.line)
		if subtract {
			total.Sub(total, term)
		} else {
			total.Add(total, term)
		}
	}
}

// Replace the initial coefficients of the terms containing y by
// those of P(x,w+1)-P(x,w). This conversion happens only once.
func (s *workBH) differenceBH(q cubicBH) {
	for i := 0; i < 3; i++ {
		q[i].Add(q[i], q[i+4])
		if i < 2 {
			q[i].Add(q[i], q[i+7])
		}
		q[i+4].Lsh(q[i+4], 1)
		if i < 2 {
			s.addProductBH(q[i+4], q[i+7], big.NewInt(3))
			q[i+7].Mul(q[i+7], big.NewInt(3))
		}
	}
	q[0].Add(q[0], q[9])
	s.addProductBH(q[7], q[9], big.NewInt(6))
	q[9].Lsh(q[9], 2)
	q[4].Add(q[4], q[9])
}

// Translate w by v in each coefficient of x. Then do the same with
// u on each homogeneous part to replace w by w+u*x. Repeated adjacent
// additions implement the binomial coefficients, with no divisions.
func (s *workBH) shiftBH(q cubicBH, u, v *big.Int) {
	if v.Sign() != 0 {
		s.addProductBH(q[7], q[9], v)
		s.addProductBH(q[4], q[7], v)
		s.addProductBH(q[5], q[8], v)
		s.addProductBH(q[7], q[9], v)
		s.addProductBH(q[0], q[4], v)
		s.addProductBH(q[1], q[5], v)
		s.addProductBH(q[2], q[6], v)
		s.addProductBH(q[4], q[7], v)
		s.addProductBH(q[5], q[8], v)
		s.addProductBH(q[7], q[9], v)
	}
	if u.Sign() != 0 {
		s.addProductBH(q[8], q[9], u)
		s.addProductBH(q[6], q[8], u)
		s.addProductBH(q[5], q[7], u)
		s.addProductBH(q[8], q[9], u)
		s.addProductBH(q[1], q[4], u)
		s.addProductBH(q[2], q[5], u)
		s.addProductBH(q[3], q[6], u)
		s.addProductBH(q[5], q[7], u)
		s.addProductBH(q[6], q[8], u)
		s.addProductBH(q[8], q[9], u)
	}
}

// A residual with one or two levels needs only Q(x,0) and Q(x,1).
func (s *workBH) tailBH(total *big.Int, q cubicBH, h, step, off, d int64, subtract bool) {
	var tail big.Int
	for z := int64(0); z < h; z++ {
		s.powersBH((step*z+off)/d, false)
		if z == 1 {
			for i := 0; i < 3; i++ {
				q[i].Add(q[i], q[i+4])
			}
			q[0].Add(q[0], q[7])
			q[0].Add(q[0], q[9])
			q[1].Add(q[1], q[8])
		}
		for i := 0; i < 4; i++ {
			s.addProductBH(&tail, q[i], &s.moments[i])
		}
	}
	tail.Mul(&tail, big.NewInt(12))
	if subtract {
		total.Sub(total, &tail)
	} else {
		total.Add(total, &tail)
	}
}

// fourthBH computes the exact sum of P(x, floor((a*x+b)/d)).
// At each step take the nearest integer slope, leaving a nondecreasing
// residual staircase whose denominator will at least halve on exchange.
func fourthBH(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	if n <= 2 {
		// At x=0 only pure y terms survive. At x=1 all x powers are 1.
		var numerator, y, point big.Int
		numerator.Set(b)
		for x := int64(0); x < n; x++ {
			y.Div(&numerator, big.NewInt(d))
			point.SetInt64(0)
			for j := 4; j >= 0; j-- {
				point.Mul(&point, &y)
				for k := j; k <= 4 && (x == 1 || k == j); k++ {
					point.Add(&point, c[k*(k+1)/2+j])
				}
			}
			total.Add(total, &point)
			numerator.Add(&numerator, big.NewInt(a))
		}
		return total
	}

	var s workBH
	// The nearest slope is zero on (-d/2,d/2], including the upper tie.
	s.powersBH(n, c[10].Sign() != 0 || 2*a <= -d || 2*a > d)
	for i, index := range [...]int{0, 1, 3, 6, 10} {
		s.addProductBH(total, c[index], &s.moments[i])
	}
	var q cubicBH
	nonzero := false
	for i, index := range [...]int{2, 4, 7, 11, 5, 8, 12, 9, 13, 14} {
		q[i] = c[index]
		nonzero = nonzero || q[i].Sign() != 0
	}
	if !nonzero {
		return total
	}

	var coeff [10]big.Int
	var u, v, r big.Int
	var offset int64
	if b.IsInt64() {
		k := b.Int64()
		base := k / d
		offset = k % d
		if offset < 0 {
			base-- // A nonzero remainder implies d > 1.
			offset += d
		}
		v.SetInt64(base)
	} else {
		var rem big.Int
		v.DivMod(b, big.NewInt(d), &rem)
		offset = rem.Int64()
	}
	first, subtract := true, false
	for {
		slope, residue := a/d, a%d
		if residue < 0 {
			slope--
			residue += d
		}
		reflected := 2*residue > d
		if reflected {
			slope++
			residue = d - residue
			offset = d - 1 - offset
		}
		u.SetInt64(slope)
		// residue*(n-1)+offset < d*n < d*2^64, so Div64 is safe.
		high, low := bits.Mul64(uint64(residue), uint64(n-1))
		low, carry := bits.Add64(low, uint64(offset), 0)
		levels, _ := bits.Div64(high+carry, low, uint64(d))
		h := int64(levels)
		if reflected {
			r.Sub(&v, big.NewInt(h))
		} else {
			r.Add(&v, big.NewInt(h))
		}
		if !first {
			s.powersBH(n, slope != 0)
		}
		s.edgeBH(total, q, &u, &r, first, subtract)
		if h == 0 {
			break
		}
		if first {
			// Only a nontrivial strip needs writable coefficients.
			// Set makes distinct integers even for aliased inputs.
			for i, src := range q {
				q[i] = coeff[i].Set(src)
			}
			total.Mul(total, big.NewInt(12))
			s.differenceBH(q)
			first = false
		}

		// For 0<=z<h the residual is <=z precisely at the prefix
		// x<L(z)=floor((d*z+d-offset+residue-1)/residue).
		// Subtract Q(x,u*x+v+z) there. Reflection instead adds
		// Q(x,u*x+v-1-z) above the lower affine edge.
		if reflected {
			v.Sub(&v, big.NewInt(1))
		} else {
			subtract = !subtract
		}
		s.shiftBH(q, &u, &v)
		if reflected {
			for _, i := range [...]int{4, 5, 6, 9} {
				q[i].Neg(q[i])
			}
		}
		off := d - offset + residue - 1
		if h <= 2 {
			s.tailBH(total, q, h, d, off, residue, subtract)
			break
		}

		// The new cost is the prefix in x. Its difference in L is
		// exactly the translated cubic with x,z exchanged.
		q[1], q[4] = q[4], q[1]
		q[2], q[7] = q[7], q[2]
		q[3], q[9] = q[9], q[3]
		q[6], q[8] = q[8], q[6]
		n, a, d = h, d, residue
		v.SetInt64(off / d)
		offset = off % d
	}
	if !first {
		total.Quo(total, big.NewInt(12))
	}
	return total
}
