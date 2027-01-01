package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Return floor(sqrt(b²-4ac)) and whether it is exact. A negative
// discriminant returns -1. Here a > 0 and |discriminant| < 2^105.
func rootBT(a, b, c int64) (int64, bool) {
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
		hi += h + carry
	} else {
		h, l := bits.Mul64(uint64(4*a), uint64(c))
		lo, carry = bits.Sub64(lo, l, 0)
		hi, carry = bits.Sub64(hi, h, carry)
		if carry != 0 {
			return -1, false
		}
	}

	// Use floating point only to start. Accept r exactly when the
	// integer remainder D-r² is between 0 and 2r inclusive.
	r := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	for {
		h, l := bits.Mul64(r, r)
		rem, t := bits.Sub64(lo, l, 0)
		top, borrow := bits.Sub64(hi, h, t)
		if borrow != 0 {
			r--
		} else if top != 0 || rem > 2*r {
			r++
		} else {
			return int64(r), rem == 0
		}
	}
}

// For a nonconstant polynomial with positive leading coefficient,
// return the inclusive interval for g <= 0, or just the roots for
// g == 0. One root is repeated. An inverted interval is empty.
func boundsBT(n, a, b, c int64, roots bool) (int64, int64) {
	if b >= 0 && c >= 0 {
		if c == 0 {
			return 0, 0
		}
		return 1, 0
	}
	l, r, d := -c, -c, b
	if a != 0 {
		// (2ax+b)² <= D. Its integer base is in [-floor√D, floor√D].
		s, exact := rootBT(a, b, c)
		if s < 0 || roots && !exact {
			return 1, 0
		}
		l, r, d = -b-s, -b+s, 2*a
	} else if !roots {
		l = 0
	}
	if r < 0 {
		return 1, 0
	}
	if !roots {
		return (max(l, 0) + d - 1) / d, min(r/d, n-1)
	}
	x, y := l/d, r/d
	left := l >= 0 && x < n && x*d == l
	right := y < n && y*d == r
	if left && right {
		return x, y
	}
	if left {
		return x, x
	}
	if right {
		return y, y
	}
	return 1, 0
}

// Two's complement, least significant word first. Each scaled Horner
// coefficient has magnitude below 2^25. Four factors at most 10^15
// leave even three combined evaluations well within 256 signed bits.
type wideBT [4]uint64

func signedBT(v int64) wideBT {
	s := uint64(v >> 63)
	return wideBT{uint64(v), s, s, s}
}

func (w *wideBT) stepBT(m uint64, c int64) {
	// Compute w*m+c. Carry the sign extension of a negative addend.
	for i, v := range w {
		h, l := bits.Mul64(v, m)
		l, carry := bits.Add64(l, uint64(c), 0)
		w[i] = l
		c = int64(h+carry) + (c >> 63)
	}
}

func (w *wideBT) addBT(v wideBT) {
	var carry uint64
	for i := range w {
		w[i], carry = bits.Add64(w[i], v[i], carry)
	}
}

func (w *wideBT) subBT(v wideBT) {
	var borrow uint64
	for i := range w {
		w[i], borrow = bits.Sub64(w[i], v[i], borrow)
	}
}

// Keep the common factor 12 through all additions and divide once.
// For a prefix [0,m), write k=m-1. The sums of 1,x,x²,x³ scaled
// by 12 are 12m, 6mk, 2mk(2k+1), 3m²k² respectively.
func chargeBT(m int64, c [4]int64, point bool) wideBT {
	a, b, d, e := 3*c[3], 4*c[2], 6*c[1]+2*c[2], 12*c[0]
	k, last := m-1, m
	if point {
		a, b, d = 12*c[3], 12*c[2], 12*c[1]
		k, last = m, 1
	}
	// With factors <= 2^9 even a scaled charge difference fits int64.
	if m <= 512 {
		return signedBT((((a*m+b)*k+d)*k + e) * last)
	}
	if a == 0 && b == 0 {
		w := signedBT(e)
		if d != 0 {
			w = signedBT(d)
			w.stepBT(uint64(k), e)
		}
		if !point {
			w.stepBT(uint64(last), 0)
		}
		return w
	}
	w := signedBT(a)
	w.stepBT(uint64(m), b)
	w.stepBT(uint64(k), d)
	w.stepBT(uint64(k), e)
	if !point {
		w.stepBT(uint64(last), 0)
	}
	return w
}

func (w wideBT) resultBT() *big.Int {
	if w[1] == uint64(int64(w[0])>>63) && w[2] == w[1] && w[3] == w[1] {
		return big.NewInt(int64(w[0]) / 12)
	}
	negative := int64(w[3]) < 0
	if negative {
		var mag wideBT
		mag.subBT(w)
		w = mag
	}
	var words [256 / bits.UintSize]big.Word
	var rem uint64
	for i := 3; i >= 0; i-- {
		q, r := bits.Div64(rem, w[i], 12)
		rem = r
		if bits.UintSize == 64 {
			words[i] = big.Word(q)
		} else {
			words[2*i], words[2*i+1] = big.Word(q), big.Word(q>>32)
		}
	}
	z := new(big.Int).SetBits(words[:])
	if negative {
		z.Neg(z)
	}
	return z
}

func rateBT(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if yes == no {
		return chargeBT(n, yes, false).resultBT()
	}
	c, b, a := guard[0], guard[1], guard[2]
	// Normalize to <= 0 or == 0. On integers, g < 0 means g+1 <= 0.
	roots := op == "==" || op == "!="
	if op == ">" || op == ">=" || op == "!=" {
		yes, no = no, yes
	}
	if op == "<" || op == ">=" {
		c++
	}
	if n == 1 || a == 0 && b == 0 {
		if c == 0 || !roots && c < 0 {
			no = yes
		}
		return chargeBT(n, no, false).resultBT()
	}
	if a < 0 || a == 0 && b < 0 {
		a, b, c = -a, -b, -c
		if !roots {
			yes, no = no, yes
			c++
		}
	}
	l, r := boundsBT(n, a, b, c, roots)
	if l > r {
		return chargeBT(n, no, false).resultBT()
	}
	// Start from the final interval's charge and correct earlier
	// prefixes. For equality, only the individual roots need changes.
	var diff [4]int64
	for i := range diff {
		diff[i] = yes[i] - no[i]
	}
	var w wideBT
	if roots {
		w = chargeBT(n, no, false)
		w.addBT(chargeBT(l, diff, true))
		if l != r {
			w.addBT(chargeBT(r, diff, true))
		}
	} else {
		if r+1 == n {
			w = chargeBT(n, yes, false)
		} else {
			w = chargeBT(n, no, false)
			w.addBT(chargeBT(r+1, diff, false))
		}
		if l > 0 {
			w.subBT(chargeBT(l, diff, false))
		}
	}
	return w.resultBT()
}
