package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Return floor(sqrt(b*b-4*a*c)) and whether the discriminant is square.
// Here a>0 and the shifted |c| is at most 2*10^15+1. Both products
// and their sum are below 2^104. A negative discriminant returns -1.
func rootR(a, b, c int64) (int64, bool) {
	if c == 0 {
		return max(b, -b), true
	}
	m := uint64(max(b, -b))
	h, l := bits.Mul64(m, m)
	p, q := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var carry uint64
	if c < 0 {
		l, carry = bits.Add64(l, q, 0)
		h, _ = bits.Add64(h, p, carry)
	} else {
		l, carry = bits.Sub64(l, q, 0)
		h, carry = bits.Sub64(h, p, carry)
		if carry != 0 {
			return -1, false
		}
	}

	// The estimate is used only after proving r^2 <= D < (r+1)^2.
	r := uint64(math.Sqrt(float64(h)*0x1p64 + float64(l)))
	for check := 0; check < 2; check++ {
		p, q = bits.Mul64(r, r)
		rem, borrow := bits.Sub64(l, q, 0)
		high, borrow := bits.Sub64(h, p, borrow)
		if borrow != 0 {
			r--
		} else if high == 0 && rem <= 2*r {
			return int64(r), rem == 0
		} else {
			r++
		}
	}

	return newtonR(h, l)
}

// For 0 < D < 2^104 the iterates stay at or above floor(sqrt(D)),
// strictly above h. Div64 is safe and the sum fits in 54 bits.
func newtonR(h, l uint64) (int64, bool) {
	k := bits.Len64(l)
	if h != 0 {
		k = 64 + bits.Len64(h)
	}
	r := uint64(1) << ((k + 1) / 2)
	for {
		div, rest := bits.Div64(h, l, r)
		if div >= r {
			return int64(r), div == r && rest == 0
		}
		r = (r + div) / 2
	}
}

// For a positive leading coefficient the nonpositive set is one closed
// interval. For equality return only the first and last integral roots.
// An inverted pair denotes the empty set.
func spanR(n, a, b, c int64, equal bool) (int64, int64) {
	if a == 0 { // b>0
		if c > 0 {
			return 1, 0
		}
		last := -c / b
		if !equal {
			return 0, min(n-1, last)
		}
		if last < n && c%b == 0 {
			return last, last
		}
		return 1, 0
	}
	if c > 0 && b >= -a {
		return 1, 0
	}
	s, square := rootR(a, b, c)
	if s < 0 || s < b || equal && !square {
		return 1, 0
	}

	// 4*a*g(x) = (2*a*x+b)^2 - D. The square root is below 2^52.
	// The two numerators and the ceiling adjustment fit in int64.
	d, lo, hi := 2*a, -b-s, -b+s
	if !equal {
		return (max(lo, 0) + d - 1) / d, min(n-1, hi/d)
	}
	first, last := lo/d, hi/d
	left := lo >= 0 && lo%d == 0 && first < n
	right := hi%d == 0 && last < n
	if left && right {
		return first, last
	}
	if left {
		return first, first
	}
	if right {
		return last, last
	}
	return 1, 0
}

// With n<=2048 even a difference of rates has absolute sum bounded
// by 2*10^6 * (S0+S1+S2+S3) < 8.81*10^18. Here Sj sums x^j.
func prefixR(n int64, c [4]int64) int64 {
	s := n * (n - 1) / 2
	return n*c[0] + s*(c[1]+s*c[3]) + s*(2*n-1)/3*c[2]
}

func atR(x int64, c [4]int64) int64 {
	return c[0] + x*(c[1]+x*(c[2]+x*c[3]))
}

// Evaluate either a charge or its discrete primitive, always scaled by
// twelve. Horner evaluation uses a single big integer for all stages.
// The transformed coefficients have magnitude at most 4*10^7.
func scaledR(dst *big.Int, x int64, c [4]int64, point bool) {
	a, b, d, e := c[0], c[1], c[2], c[3]
	if point {
		a, b, d, e = 12*a, 12*b, 12*d, 12*e
	} else {
		a, b, d, e = 12*a-6*b+2*d, 6*b-6*d+3*e, 4*d-6*e, 3*e
	}
	k := big.NewInt(x)
	dst.SetInt64(e)
	dst.Mul(dst, k).Add(dst, big.NewInt(d))
	dst.Mul(dst, k).Add(dst, big.NewInt(b))
	dst.Mul(dst, k).Add(dst, big.NewInt(a))
	if !point {
		dst.Mul(dst, k)
	}
}

func rateR(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	c, b, a := guard[0], guard[1], guard[2]
	// Reduce to <= or ==. A unit shift converts < to <= on integers.
	// Negating a weak inequality complements the test after that shift.
	equal := op == "==" || op == "!="
	if op == ">" || op == ">=" || op == "!=" {
		yes, no = no, yes
	}
	if op == "<" || op == ">=" {
		c++
	}
	if a < 0 || a == 0 && b < 0 {
		a, b, c = -a, -b, -c
		if !equal {
			c++
			yes, no = no, yes
		}
	}
	if n <= 4 {
		// |g(x)| <= 26*10^15+1 here, and each charge fits in 4*10^7.
		var sum int64
		for x := int64(0); x < n; x++ {
			v := c + x*(b+a*x)
			price := no
			if v == 0 || !equal && v < 0 {
				price = yes
			}
			sum += atR(x, price)
		}
		return big.NewInt(sum)
	}

	// Pay one baseline everywhere. A suffix can be handled with just
	// one prefix correction by switching the baseline.
	lo, hi := int64(1), int64(0)
	if yes != no {
		if a == 0 && b == 0 {
			if c == 0 || !equal && c < 0 {
				no = yes
			}
		} else {
			lo, hi = spanR(n, a, b, c, equal)
			if !equal && hi == n-1 && lo < hi {
				no, yes = yes, no
				lo, hi = 0, lo-1
			}
		}
	}
	points := equal || lo == hi
	if yes[1]|yes[2]|yes[3]|no[1]|no[2]|no[3] == 0 {
		count := max(0, hi-lo+1)
		if points {
			count = min(count, 2)
		}
		// Bound both products and their sum by n times the larger magnitude.
		h, l := bits.Mul64(uint64(n), uint64(max(yes[0], -yes[0], no[0], -no[0])))
		if h == 0 && l <= math.MaxInt64 {
			return big.NewInt(count*yes[0] + (n-count)*no[0])
		}
		v := new(big.Int).Mul(big.NewInt(count), big.NewInt(yes[0]))
		return v.Add(v, new(big.Int).Mul(big.NewInt(n-count), big.NewInt(no[0])))
	}
	change := [4]int64{yes[0] - no[0], yes[1] - no[1], yes[2] - no[2], yes[3] - no[3]}
	if n <= 2048 {
		sum := prefixR(n, no)
		if lo <= hi {
			if points {
				sum += atR(lo, change)
				if lo != hi {
					sum += atR(hi, change)
				}
			} else {
				sum += prefixR(hi+1, change) - prefixR(lo, change)
			}
		}
		return big.NewInt(sum)
	}

	sum := new(big.Int)
	if no != [4]int64{} {
		scaledR(sum, n, no, false)
	}
	if lo <= hi {
		var term big.Int
		if points {
			scaledR(&term, lo, change, true)
			sum.Add(sum, &term)
			if lo != hi {
				scaledR(&term, hi, change, true)
				sum.Add(sum, &term)
			}
		} else {
			scaledR(&term, hi+1, change, false)
			sum.Add(sum, &term)
			if lo != 0 {
				scaledR(&term, lo, change, false)
				sum.Sub(sum, &term)
			}
		}
	}
	return sum.Quo(sum, big.NewInt(12))
}
