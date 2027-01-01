package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Translate every test to equality or <= on a convex quadratic (or
// nondecreasing affine function). On integer arguments f>0 iff 1-f<=0.
func rateAA(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	c, b, a := guard[0], guard[1], guard[2]
	equal := op == "==" || op == "!="
	switch op {
	case "!=":
		yes, no = no, yes
	case "<":
		c++
	case ">":
		a, b, c = -a, -b, 1-c
	case ">=":
		a, b, c = -a, -b, -c
	}
	if a < 0 || (a == 0 && b < 0) {
		a, b, c = -a, -b, -c
		if !equal {
			c++
			yes, no = no, yes
		}
	}
	if n <= 6 {
		// Here even the largest guard fits in a signed word.
		var s int64
		for x := int64(0); x < n; x++ {
			g := c + x*(b+x*a)
			w := no
			if g == 0 || (!equal && g < 0) {
				w = yes
			}
			s += w[0] + x*(w[1]+x*(w[2]+x*w[3]))
		}
		return big.NewInt(s)
	}
	if a == 0 && b == 0 {
		if c == 0 || (!equal && c < 0) {
			no = yes
		}
		return prefixAA(n, no).integerAA()
	}
	if yes == no || (b >= 0 && c > 0) {
		return prefixAA(n, no).integerAA()
	}

	// For a>0 the test is |2ax+b| <= sqrt(b²-4ac). An integer
	// left side lets us round the square root down exactly.
	left, right, den := int64(0), -c, b
	if a != 0 {
		root, square := rootAA(a, b, c)
		if root < 0 || (equal && !square) {
			return prefixAA(n, no).integerAA()
		}
		left, right, den = -b-root, -b+root, 2*a
	} else if equal {
		left = right
	}
	if right < 0 {
		return prefixAA(n, no).integerAA()
	}
	if equal {
		sum := prefixAA(n, no)
		delta := differenceAA(yes, no)
		for i, v := range [2]int64{left, right} {
			if v < 0 || (i == 1 && left == right) || v%den != 0 {
				continue
			}
			if x := v / den; x < n {
				sum.addAA(pointAA(x, delta))
			}
		}
		return sum.integerAA()
	}
	lo, hi := max(int64(0), (left+den-1)/den), min(n, right/den+1)
	if lo >= hi {
		return prefixAA(n, no).integerAA()
	}

	// Charge each prefix at most once. At the upper boundary switch
	// from the outside price to the inside price, and back at lo.
	var sum wideAA
	if hi == n {
		sum = prefixAA(n, yes)
	} else {
		sum = prefixAA(n, no)
		sum.addAA(prefixAA(hi, differenceAA(yes, no)))
	}
	if lo != 0 {
		sum.addAA(prefixAA(lo, differenceAA(no, yes)))
	}
	return sum.integerAA()
}

// A negative discriminant returns -1. Its absolute value is below 2^104.
// The floating point estimate is accepted only after a full integer test.
// A miss tries its neighbor, then bisects the remaining integer interval.
func rootAA(a, b, c int64) (int64, bool) {
	if b < 0 {
		b = -b
	}
	if c == 0 {
		return b, true
	}
	hi, lo := bits.Mul64(uint64(b), uint64(b))
	var carry uint64
	if c < 0 {
		h, l := bits.Mul64(uint64(4*a), uint64(-c))
		lo, carry = bits.Add64(lo, l, 0)
		hi, _ = bits.Add64(hi, h, carry)
	} else {
		h, l := bits.Mul64(uint64(4*a), uint64(c))
		lo, carry = bits.Sub64(lo, l, 0)
		hi, carry = bits.Sub64(hi, h, carry)
		if carry != 0 {
			return -1, false
		}
	}
	lower, upper := uint64(0), uint64(1)<<52
	r := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	for attempt := 0; ; attempt++ {
		h, l := bits.Mul64(r, r)
		rem, borrow := bits.Sub64(lo, l, 0)
		top, borrow := bits.Sub64(hi, h, borrow)
		if borrow != 0 {
			upper = r - 1
			r = upper
		} else if top == 0 && rem <= 2*r {
			// 0 <= discriminant-r² < 2r+1
			return int64(r), rem == 0
		} else {
			lower = r + 1
			r = lower
		}
		if attempt != 0 {
			r = (lower + upper) >> 1
		}
	}
}

func differenceAA(p, q [4]int64) [4]int64 {
	return [4]int64{p[0] - q[0], p[1] - q[1], p[2] - q[2], p[3] - q[3]}
}

func pointAA(x int64, p [4]int64) wideAA {
	if x <= 8192 {
		// Even the difference of the two charges fits at this scale.
		return signedAA(p[0] + x*(p[1]+x*(p[2]+x*p[3])))
	}
	s := signedAA(p[3])
	for i := 2; i >= 0; i-- {
		s.stepAA(uint64(x), p[i])
	}
	return s
}

func prefixAA(n int64, p [4]int64) wideAA {
	if p == [4]int64{} {
		return wideAA{}
	}
	if n <= 2048 {
		// The sum of all four power sums times 2*10^6 is below 2^63.
		t := n * (n - 1) / 2
		return signedAA(n*p[0] + t*p[1] + (t*(2*n-1)/3)*p[2] + t*t*p[3])
	}
	// Twelve times the prefix is a*n^4+b*n³+c*n²+d*n.
	// Substitute n=6q+r so every coefficient in q is integral.
	// The linear coefficient divides by two with b,d even. The constant
	// divides by twelve exactly because it is the prefix at r.
	a, b := 3*p[3], 4*p[2]-6*p[3]
	c, d := 6*p[1]-6*p[2]+3*p[3], 12*p[0]-6*p[1]+2*p[2]
	q, r := uint64(n/6), n%6
	s := signedAA(108 * a)
	s.stepAA(q, 72*a*r+18*b)
	s.stepAA(q, (18*a*r+9*b)*r+3*c)
	s.stepAA(q, (((4*a*r+3*b)*r+2*c)*r+d)/2)
	s.stepAA(q, (((a*r+b)*r+c)*r+d)*r/12)
	return s
}

// Four little-endian words in two's complement. The shifted prefix has
// coefficients below 2^32 in magnitude and q<2^48. Its Horner steps and
// the sum of at most three contributions stay below 2^228 in magnitude.
// Carry beyond the sign extension can be discarded. Only the final
// conversion needs dynamically allocated words.
type wideAA [4]uint64

func signedAA(x int64) wideAA {
	s := uint64(x >> 63)
	return wideAA{uint64(x), s, s, s}
}

func (v *wideAA) addAA(w wideAA) {
	var c uint64
	v[0], c = bits.Add64(v[0], w[0], 0)
	v[1], c = bits.Add64(v[1], w[1], c)
	v[2], c = bits.Add64(v[2], w[2], c)
	v[3], _ = bits.Add64(v[3], w[3], c)
}

// Horner step v = v*x + k for a nonnegative one-word x.
func (v *wideAA) stepAA(x uint64, k int64) {
	if *v == (wideAA{}) {
		*v = signedAA(k)
		return
	}
	h0, l0 := bits.Mul64(v[0], x)
	h1, l1 := bits.Mul64(v[1], x)
	h2, l2 := bits.Mul64(v[2], x)
	_, l3 := bits.Mul64(v[3], x)
	v[0] = l0
	var c uint64
	v[1], c = bits.Add64(l1, h0, 0)
	v[2], c = bits.Add64(l2, h1, c)
	v[3], _ = bits.Add64(l3, h2, c)
	v.addAA(signedAA(k))
}

func (v wideAA) integerAA() *big.Int {
	if v == signedAA(int64(v[0])) {
		return big.NewInt(int64(v[0]))
	}
	negative := v[3]>>63 != 0
	if negative {
		var borrow uint64
		for i := range v {
			v[i], borrow = bits.Sub64(0, v[i], borrow)
		}
	}
	words := make([]big.Word, 256/bits.UintSize)
	for i := range words {
		bit := i * bits.UintSize
		words[i] = big.Word(v[bit/64] >> (bit % 64))
	}
	z := new(big.Int).SetBits(words)
	if negative {
		z.Neg(z)
	}
	return z
}
