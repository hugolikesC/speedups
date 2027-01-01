package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Return floor(sqrt(D)) and whether D is a square. The floating-point
// seed is accepted only with the exact certificate 0 <= D-r² <= 2r.
func rootCR(hi, lo uint64) (int64, bool) {
	r := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	h, l := bits.Mul64(r, r)
	l, borrow := bits.Sub64(lo, l, 0)
	h, borrow = bits.Sub64(hi, h, borrow)
	if borrow == 0 {
		if h == 0 && l <= 2*r {
			return int64(r), l == 0
		}
		r = 1 << 52 // D < 2^104, so this is a strict upper bound.
	}
	// From above the root, integer Newton steps decrease to its
	// floor. The divisor exceeds hi, so each quotient fits one word.
	for {
		q, rem := bits.Div64(hi, lo, r)
		if q >= r {
			return int64(r), q == r && rem == 0
		}
		r = (r + q) / 2
	}
}

// For a positive leading coefficient, g<=0 is a single closed interval.
// For g==0 return just the two endpoints that actually solve it, using
// the same endpoint twice for a single solution. First > last means empty.
func spanCR(n, a, b, c int64, equal bool) (int64, int64) {
	// Successive differences start at a+b and cannot decrease.
	if c > 0 && b >= -a {
		return 1, 0
	}
	left, right, den := -c, -c, b
	if a == 0 {
		if !equal {
			left = 0
		}
	} else {
		// (2*a*x+b)² <= b²-4*a*c. Even after a strict test increments
		// c, the discriminant has magnitude at most 2*10^31+8*10^15.
		r := max(b, -b)
		if c != 0 {
			hi, lo := bits.Mul64(uint64(r), uint64(r))
			h, l := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
			var carry uint64
			if c > 0 {
				lo, carry = bits.Sub64(lo, l, 0)
				hi, carry = bits.Sub64(hi, h, carry)
				if carry != 0 {
					return 1, 0
				}
			} else {
				lo, carry = bits.Add64(lo, l, 0)
				hi, _ = bits.Add64(hi, h, carry)
			}
			var square bool
			r, square = rootCR(hi, lo)
			if equal && !square {
				return 1, 0
			}
		}
		left, right, den = -b-r, -b+r, 2*a
	}
	// right is nonnegative after the initial monotonicity check.
	// |b| + r + 2*a < 1.1*10^16, including the ceiling adjustment.
	if !equal {
		return (max(left, 0) + den - 1) / den, min(n-1, right/den)
	}
	lo, hi := left/den, right/den
	first := left >= 0 && left%den == 0 && lo < n
	last := right%den == 0 && hi < n
	if first {
		if last {
			return lo, hi
		}
		return lo, lo
	}
	if last {
		return hi, hi
	}
	return 1, 0
}

// Price differences are bounded by 2*10^6. For x<=1024 the magnitude
// of either the point or its prefix sum is below 5.6*10^17.
func smallCR(x int64, c [4]int64, point bool) int64 {
	if point {
		return c[0] + x*(c[1]+x*(c[2]+x*c[3]))
	}
	p := x * (x - 1) / 2
	return x*c[0] + p*(c[1]+p*c[3]) + p*(2*x-1)/3*c[2]
}

// Evaluate a charge at x or its prefix over [0,x).
func evalCR(out *big.Int, x int64, c [4]int64, point bool) {
	if x <= 1024 {
		out.SetInt64(smallCR(x, c, point))
		return
	}
	if c[1] == 0 && c[2] == 0 && c[3] == 0 {
		out.SetInt64(c[0])
		if !point {
			out.Mul(out, big.NewInt(x))
		}
		return
	}
	if !point {
		// Factor x/12 out of the quartic prefix. The remaining
		// coefficients have magnitude at most 40 million.
		c = [4]int64{12*c[0] - 6*c[1] + 2*c[2], 6*c[1] - 6*c[2] + 3*c[3], 4*c[2] - 6*c[3], 3 * c[3]}
	}
	var t, v big.Int
	t.SetInt64(x)
	out.SetInt64(c[3])
	for i := 2; i >= 0; i-- {
		out.Mul(out, &t)
		out.Add(out, v.SetInt64(c[i]))
	}
	if !point {
		out.Mul(out, &t)
		out.Quo(out, v.SetInt64(12))
	}
}

func rateCR(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	out := new(big.Int)
	if n == 0 {
		return out
	}
	// First choose the charge on the lower side or at equality.
	// Negating a decreasing line or a downward parabola exchanges
	// the sides and reverses inclusion of zero for inequalities.
	c, b, a := guard[0], guard[1], guard[2]
	equal := op == "==" || op == "!="
	strict := op == "<" || op == ">="
	if op == ">" || op == ">=" || op == "!=" {
		yes, no = no, yes
	}
	if a < 0 || (a == 0 && b < 0) {
		a, b, c = -a, -b, -c
		if !equal {
			yes, no = no, yes
			strict = !strict
		}
	}
	if strict { // g<0 iff g+1<=0 at integer positions
		c++
	}
	if n == 1 || (a == 0 && b == 0) || yes == no {
		if c == 0 || (!equal && c < 0) {
			no = yes
		}
		evalCR(out, n, no, false)
		return out
	}
	if n <= 8 {
		// At x<=7 the guard stays below 1.15*10^17 in magnitude.
		var total int64
		for x := int64(0); x < n; x++ {
			g := c + x*(b+x*a)
			w := no
			if g == 0 || (!equal && g < 0) {
				w = yes
			}
			total += smallCR(x, w, true)
		}
		return out.SetInt64(total)
	}

	lo, hi := spanCR(n, a, b, c, equal)
	if lo > hi {
		evalCR(out, n, no, false)
		return out
	}
	if !equal && lo == 0 && hi == n-1 {
		evalCR(out, n, yes, false)
		return out
	}
	var delta [4]int64
	for i := range delta {
		delta[i] = yes[i] - no[i]
	}
	// At most three bounded terms, with only the final result boxed.
	if n <= 1024 {
		total := smallCR(n, no, false)
		if equal {
			total += smallCR(lo, delta, true)
			if hi != lo {
				total += smallCR(hi, delta, true)
			}
		} else {
			total += smallCR(hi+1, delta, false) - smallCR(lo, delta, false)
		}
		return out.SetInt64(total)
	}
	var term big.Int
	if equal {
		evalCR(out, n, no, false)
		evalCR(&term, lo, delta, true)
		out.Add(out, &term)
		if hi != lo {
			evalCR(&term, hi, delta, true)
			out.Add(out, &term)
		}
		return out
	}
	// Apply the price difference on [lo,hi]. A run reaching the
	// final tick can use the inside price for the complete prefix.
	if hi == n-1 {
		evalCR(out, n, yes, false)
	} else {
		evalCR(out, n, no, false)
		evalCR(&term, hi+1, delta, false)
		out.Add(out, &term)
	}
	if lo != 0 {
		evalCR(&term, lo, delta, false)
		out.Sub(out, &term)
	}
	return out
}
