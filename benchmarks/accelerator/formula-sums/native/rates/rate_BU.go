package main

import (
	"math"
	"math/big"
	"math/bits"
)

// D = b² - 4ac fits in 105 bits. Return floor(sqrt(D)), or -1 if D<0.
func rootBU(a, b, c int64) (int64, bool) {
	if c == 0 {
		return max(b, -b), true
	}
	v := uint64(max(b, -b))
	h, l := bits.Mul64(v, v)
	p, q := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var k uint64
	if c > 0 {
		l, k = bits.Sub64(l, q, 0)
		h, k = bits.Sub64(h, p, k)
		if k != 0 {
			return -1, false
		}
	} else {
		l, k = bits.Add64(l, q, 0)
		h, _ = bits.Add64(h, p, k)
	}
	// Floating point gives only a starting guess. Correct in integers
	// until 0 <= D-r² < 2r+1, including either side of a perfect square.
	r := uint64(math.Sqrt(float64(h)*0x1p64 + float64(l)))
	for {
		u, w := bits.Mul64(r, r)
		rem, borrow := bits.Sub64(l, w, 0)
		top, borrow := bits.Sub64(h, u, borrow)
		if borrow != 0 {
			r--
		} else if top != 0 || rem > 2*r {
			r++
		} else {
			return int64(r), rem == 0
		}
	}
}

// For a nonconstant convex quadratic or increasing line, locate the
// inclusive interval g<=0. For equality return just the first and last
// integral roots in the domain. An inverted pair means no matches.
func boundsBU(n, a, b, c int64, equal bool) (int64, int64) {
	if b >= 0 && c > 0 {
		return 1, 0
	}
	if a == 0 {
		last := -c / b
		if equal {
			if last >= n || last*b != -c {
				return 1, 0
			}
			return last, last
		}
		return 0, min(n-1, last)
	}
	// 4a*g(x)=(2ax+b)²-D. Only the integer part of the root
	// matters for the inequality, so no large x products are needed.
	r, square := rootBU(a, b, c)
	if r < 0 || (equal && !square) || r < b {
		return 1, 0
	}
	d := 2 * a
	if equal {
		lo, hi := n, int64(-1)
		for _, z := range [2]int64{-b - r, -b + r} {
			if z >= 0 && z%d == 0 && z/d < n {
				lo = min(lo, z/d)
				hi = z / d
			}
		}
		return lo, hi
	}
	return (max(0, -b-r) + d - 1) / d, min(n-1, (r-b)/d)
}

// Signed arithmetic modulo 2^256. Even 12 times a prefix with
// coefficient differences is below 12*4*2e6*(1e15)^4 < 2^226.
type wideBU [4]uint64

func signedBU(x int64) wideBU {
	s := uint64(x >> 63)
	return wideBU{uint64(x), s, s, s}
}

func (z *wideBU) addBU(w wideBU) {
	var k uint64
	z[0], k = bits.Add64(z[0], w[0], 0)
	z[1], k = bits.Add64(z[1], w[1], k)
	z[2], k = bits.Add64(z[2], w[2], k)
	z[3] += w[3] + k
}

func (z *wideBU) scaleBU(x uint64) {
	a, l := bits.Mul64(z[0], x)
	b, m := bits.Mul64(z[1], x)
	c, h := bits.Mul64(z[2], x)
	var k uint64
	z[0] = l
	z[1], k = bits.Add64(m, a, 0)
	z[2], k = bits.Add64(h, b, k)
	z[3] = z[3]*x + c + k
}

// Return 12 times one charge or its prefix through x-1. The prefix
// polynomial has first difference 12*c(x) and vanishes at zero.
func partBU(x int64, c [4]int64, point bool) wideBU {
	if point {
		c = [4]int64{12 * c[0], 12 * c[1], 12 * c[2], 12 * c[3]}
	} else {
		c = [4]int64{12*c[0] - 6*c[1] + 2*c[2], 6*c[1] - 6*c[2] + 3*c[3], 4*c[2] - 6*c[3], 3 * c[3]}
	}
	// With |delta| <= 2e6 each scaled prefix fits int64 through 1024.
	if x <= 1024 {
		y := ((c[3]*x+c[2])*x+c[1])*x + c[0]
		if !point {
			y *= x
		}
		return signedBU(y)
	}
	j := 3
	for j > 0 && c[j] == 0 {
		j--
	}
	y := signedBU(c[j])
	for ; j > 0; j-- {
		y.scaleBU(uint64(x))
		y.addBU(signedBU(c[j-1]))
	}
	if !point {
		y.scaleBU(uint64(x))
	}
	return y
}

func (z wideBU) answerBU() *big.Int {
	s := uint64(int64(z[0]) >> 63)
	if z[1] == s && z[2] == s && z[3] == s {
		return big.NewInt(int64(z[0]) / 12)
	}
	neg := z[3]>>63 != 0
	if neg {
		var b uint64
		for j, w := range z {
			z[j], b = bits.Sub64(0, w, b)
		}
	}
	var rem uint64
	words := make([]big.Word, 256/bits.UintSize)
	for j := 3; j >= 0; j-- {
		v, r := bits.Div64(rem, z[j], 12)
		rem = r
		if bits.UintSize == 64 {
			words[j] = big.Word(v)
		} else {
			words[2*j], words[2*j+1] = big.Word(v), big.Word(v>>32)
		}
	}
	out := new(big.Int).SetBits(words)
	if neg {
		out.Neg(out)
	}
	return out
}

func rateBU(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if yes == no {
		return partBU(n, no, false).answerBU()
	}
	c, b, a := guard[0], guard[1], guard[2]
	flip := a < 0 || a == 0 && b < 0
	if flip {
		a, b, c = -a, -b, -c
	}
	// Complement by swapping the prices. A strict integer test g<0
	// becomes g+1<=0 before locating boundaries.
	equal := op == "==" || op == "!="
	if equal {
		if op == "!=" {
			yes, no = no, yes
		}
	} else {
		strict := len(op) == 1
		if (op[0] == '<') == flip {
			yes, no = no, yes
			strict = !strict
		}
		if strict {
			c++
		}
	}
	if n == 1 || a == 0 && b == 0 {
		if c == 0 || !equal && c < 0 {
			no = yes
		}
		if n == 1 {
			return big.NewInt(no[0])
		}
		return partBU(n, no, false).answerBU()
	}
	lo, hi := boundsBU(n, a, b, c, equal)
	if hi < lo {
		return partBU(n, no, false).answerBU()
	}
	// A matching suffix needs only one prefix correction. Two
	// adjacent roots are also an interval with no gap.
	if (!equal || hi-lo <= 1) && hi == n-1 {
		if lo == 0 {
			return partBU(n, yes, false).answerBU()
		}
		if hi != lo {
			yes, no = no, yes
			lo, hi, equal = 0, lo-1, false
		}
	}
	// Price everything at the default, then adjust just the matches.
	z := partBU(n, no, false)
	for i := range yes {
		yes[i] -= no[i]
	}
	if equal || hi == lo {
		z.addBU(partBU(lo, yes, true))
		if hi != lo {
			z.addBU(partBU(hi, yes, true))
		}
	} else {
		z.addBU(partBU(hi+1, yes, false))
		if lo != 0 {
			for i := range yes {
				yes[i] = -yes[i]
			}
			z.addBU(partBU(lo, yes, false))
		}
	}
	return z.answerBU()
}
