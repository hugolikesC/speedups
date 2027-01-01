package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Compute floor(sqrt(b²-4ac)) and report whether the root is exact.
// The discriminant has magnitude below 2^104. A negative one returns -1.
func rootAE(a, b, c int64) (int64, bool) {
	b = max(b, -b)
	if c == 0 {
		return b, true
	}
	high, low := bits.Mul64(uint64(b), uint64(b))
	// A negative c converted to unsigned adds 4a to the high limb.
	// Correct it before subtracting in signed two-limb arithmetic.
	h, l := bits.Mul64(uint64(4*a), uint64(c))
	h -= uint64((c >> 63) & (4 * a))
	low, borrow := bits.Sub64(low, l, 0)
	high, _ = bits.Sub64(high, h, borrow)
	if int64(high) < 0 {
		return -1, false
	}

	// Use floating point only to pick the first trial. Certify r by
	// checking 0 <= D-r² <= 2r. Try the neighbor first on a miss,
	// then bisect the remaining bracket, independently of accuracy.
	r := uint64(math.Sqrt(float64(high)*0x1p64 + float64(low)))
	lo, hi := uint64(0), uint64(1)<<53
	for trial := 0; ; trial++ {
		h, l := bits.Mul64(r, r)
		diff, borrow := bits.Sub64(low, l, 0)
		top, borrow := bits.Sub64(high, h, borrow)
		if borrow != 0 {
			hi = r
		} else if top == 0 && diff <= 2*r {
			return int64(r), diff == 0
		} else {
			lo = r + 1
		}
		if trial == 0 {
			r = r + 1 - 2*borrow
		} else {
			r = (lo + hi) >> 1
		}
	}
}

// After sign normalization solve g<=0 or g==0. Return inclusive
// endpoints. For a quadratic equality only the endpoints contribute.
func spanAE(n, a, b, c int64, equal bool) (int64, int64) {
	if a == 0 && b == 0 {
		if c == 0 || c < 0 && !equal {
			return 0, n - 1
		}
		return 0, -1
	}
	if b >= 0 && c > 0 {
		return 0, -1
	}
	if a == 0 {
		last := -c / b
		if equal {
			if last >= n || b*last != -c {
				return 0, -1
			}
			return last, last
		}
		return 0, min(n-1, last)
	}

	// 4a*g(x)=(2a*x+b)²-D. All numerators and the rounding
	// adjustment below have magnitude less than 1.1*10^16.
	r, square := rootAE(a, b, c)
	if r < 0 || equal && !square || r < b {
		return 0, -1
	}
	step := 2 * a
	low, high := -b-r, r-b
	first, last := (max(low, 0)+step-1)/step, min(n-1, high/step)
	if equal && first <= last {
		// Both products are at most high after clipping.
		if first*step != low {
			if last*step != high {
				return 0, -1
			}
			first = last
		} else if last*step != high {
			last = first
		}
	}
	return first, last
}

// Signed two's-complement arithmetic with four little-endian limbs.
// Even for a price difference the scaled prefix is below 2^227.
// The carry into each limb is signed and stays between -1 and x
// after the first step. Each step retains enough limbs for the signed result.
type wideAE [4]uint64

func (w *wideAE) stepAE(x uint64, carry int64, limbs int) {
	for i := 0; i < limbs; i++ {
		h, l := bits.Mul64(w[i], x)
		l, k := bits.Add64(l, uint64(carry), 0)
		w[i] = l
		carry = int64(h+k) + (carry >> 63)
	}
	if limbs < 4 {
		w[limbs] = uint64(int64(w[limbs-1]) >> 63)
	}
}

func (w *wideAE) addAE(v wideAE) {
	var carry uint64
	for i := range w {
		w[i], carry = bits.Add64(w[i], v[i], carry)
	}
}

func (w *wideAE) negateAE() {
	var borrow uint64
	for i := range w {
		w[i], borrow = bits.Sub64(0, w[i], borrow)
	}
}

// Twelve times either the sum over [0,x) or the charge at x.
// The prefix uses ordinary power sums with their denominators cleared.
func amountAE(x int64, c [4]int64, point bool) wideAE {
	if c == [4]int64{} || x == 0 && !point {
		return wideAE{}
	}
	factor := int64(12)
	if !point {
		c = [4]int64{12*c[0] - 6*c[1] + 2*c[2], 6*c[1] - 6*c[2] + 3*c[3], 4*c[2] - 6*c[3], 3 * c[3]}
		factor = x
	}
	// At 1024 the absolute Horner bound including the final
	// multiplication is below 6.7*10^18 for coefficients up to 2*10^6.
	if x <= 1024 {
		v := factor * (c[0] + x*(c[1]+x*(c[2]+x*c[3])))
		sign := uint64(v >> 63)
		return wideAE{uint64(v), sign, sign, sign}
	}
	// A linear price needs only two limbs even after summation.
	if c[3]|c[2] == 0 {
		w := wideAE{uint64(c[1]), uint64(c[1] >> 63)}
		w.stepAE(uint64(x), c[0], 2)
		w.stepAE(uint64(factor), 0, 2)
		w[3] = w[2]
		return w
	}
	// At x<=10^15 the quadratic partial sum is below 7*10^36,
	// then the cubic below 7*10^51. Grow by one signed limb per step.
	w := wideAE{uint64(c[3]), uint64(c[3] >> 63)}
	w.stepAE(uint64(x), c[2], 2)
	w.stepAE(uint64(x), c[1], 2)
	w.stepAE(uint64(x), c[0], 3)
	w.stepAE(uint64(factor), 0, 4)
	return w
}

// Divide the complete scaled sum once. In base 2^64 the remainder
// contributes 4 times itself to the next limb since 2^64 mod 12 = 4.
func (w wideAE) resultAE() *big.Int {
	if w[1] == uint64(int64(w[0])>>63) && w[2] == w[1] && w[3] == w[1] {
		return big.NewInt(int64(w[0]) / 12)
	}
	negative := int64(w[3]) < 0
	if negative {
		w.negateAE()
	}
	var rem uint64
	for i := 3; i >= 0; i-- {
		small := 4*rem + w[i]%12
		w[i] = rem*((1<<64)/12) + w[i]/12 + small/12
		rem = small % 12
	}
	var raw [256 / bits.UintSize]big.Word
	for i := range raw {
		bit := i * bits.UintSize
		raw[i] = big.Word(w[bit/64] >> (bit % 64))
	}
	answer := new(big.Int).SetBits(raw[:])
	if negative {
		answer.Neg(answer)
	}
	return answer
}

func rateAE(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 || yes == no {
		return amountAE(n, no, false).resultAE()
	}
	c, b, a := guard[0], guard[1], guard[2]
	if n == 1 {
		a, b = 0, 0
	}
	flip := a < 0 || a == 0 && b < 0
	if flip {
		a, b, c = -a, -b, -c
	}
	equal := op == "==" || op == "!="
	// Take the complementary price when needed. On integers the
	// remaining strict inequality g<0 becomes g+1<=0.
	if op == "!=" || !equal && (op == "<" || op == "<=") == flip {
		yes, no = no, yes
	}
	if !equal && (op == "<" || op == ">=") != flip {
		c++
	}
	first, last := spanAE(n, a, b, c, equal)
	if first > last {
		return amountAE(n, no, false).resultAE()
	}
	separate := equal && a != 0 && first+1 < last
	if !separate && last == n-1 {
		if first == 0 {
			return amountAE(n, yes, false).resultAE()
		}
		// A suffix needs only one correction to the opposite price.
		yes, no = no, yes
		first, last = 0, first-1
	}

	// One base cost plus a correction on a closed interval or two roots.
	var delta [4]int64
	for i := range delta {
		delta[i] = yes[i] - no[i]
	}
	total := amountAE(n, no, false)
	if separate || first == last {
		total.addAE(amountAE(first, delta, true))
		if separate {
			total.addAE(amountAE(last, delta, true))
		}
	} else {
		total.addAE(amountAE(last+1, delta, false))
		if first > 0 {
			before := amountAE(first, delta, false)
			before.negateAE()
			total.addAE(before)
		}
	}
	return total.resultAE()
}
