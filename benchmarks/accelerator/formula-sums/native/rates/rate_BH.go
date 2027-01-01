package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Return floor(sqrt(D)) and exactness, or -1 for D < 0. Here a > 0
// and |D| = |b²-4ac| < 2^104 even after adjusting for strict tests.
func radicalBH(a, b, c int64) (int64, bool) {
	m := uint64(max(b, -b))
	if c == 0 {
		return int64(m), true
	}
	hi, lo := bits.Mul64(m, m)
	h, l := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var carry uint64
	if c < 0 {
		lo, carry = bits.Add64(lo, l, 0)
		hi, _ = bits.Add64(hi, h, carry)
	} else {
		lo, carry = bits.Sub64(lo, l, 0)
		hi, carry = bits.Sub64(hi, h, carry)
		if carry != 0 {
			return -1, false
		}
	}

	// Certify the estimate by checking 0 <= D-r² <= 2r exactly.
	// Near a square floating point may round the root up by one.
	r := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	h, l = bits.Mul64(r, r)
	if h > hi || h == hi && l > lo {
		r--
		h, l = bits.Mul64(r, r)
	}
	rem, borrow := bits.Sub64(lo, l, 0)
	if hi == h+borrow && rem <= 2*r {
		return int64(r), rem == 0
	}

	var d, root, t big.Int
	d.Lsh(d.SetUint64(hi), 64)
	d.Add(&d, t.SetUint64(lo))
	root.Sqrt(&d)
	return root.Int64(), t.Mul(&root, &root).Cmp(&d) == 0
}

// For positive leading coefficient return an inclusive interval for <=
// or the first and last roots for ==. Reversed bounds indicate no match.
func bandBH(n, a, b, c int64, equal bool) (int64, int64) {
	if b >= 0 && c > 0 {
		return 1, 0
	}
	if a == 0 {
		q := -c / b
		if !equal {
			return 0, min(n-1, q)
		}
		if q >= n || c%b != 0 {
			return 1, 0
		}
		return q, q
	}
	// 4a*g(x) = (2ax+b)²-D. Since 2ax+b is integral, replacing
	// sqrt(D) by its floor preserves both inclusive inequalities.
	root, square := radicalBH(a, b, c)
	if root < 0 || root < b || equal && !square {
		return 1, 0
	}
	den, left, right := 2*a, -root-b, root-b
	// root < 2^52, so even left+den-1 fits comfortably in int64.
	lo := max(int64(0), (left+den-1)/den)
	top := right / den
	hi := min(n-1, top)
	if equal && lo <= hi {
		first, last := left >= 0 && left%den == 0, top < n && right%den == 0
		if !first && !last {
			return 1, 0
		}
		if !first {
			lo = hi
		} else if !last {
			hi = lo
		}
	}
	return lo, hi
}

// The scaled quartic coefficients are at most 4*10^7 in magnitude.
// For n <= 10^15 even three prefixes sum to less than 2^230 in
// magnitude, so four little-endian two's complement words suffice.
type wideBH [4]uint64

func startBH(v int64) wideBH {
	sign := uint64(v >> 63)
	return wideBH{uint64(v), sign, sign, sign}
}

// Horner step w = w*x + v for x >= 0. Ignore carries past bit 255
// only. The high product word is less than x when x is positive.
func (w *wideBH) stepBH(x, v int64) {
	var carry, extra uint64
	add := uint64(v)
	for i := range w {
		hi, lo := bits.Mul64(w[i], uint64(x))
		l, c := bits.Add64(lo, carry, 0)
		carry = hi + c
		w[i], extra = bits.Add64(l, add, extra)
		add = uint64(v >> 63)
	}
}

// Twelve times the sum over [0,n), expanded in powers of n.
func prefixBH(n int64, p [4]int64) wideBH {
	w := startBH(3 * p[3])
	w.stepBH(n, 4*p[2]-6*p[3])
	w.stepBH(n, 6*p[1]-6*p[2]+3*p[3])
	w.stepBH(n, 12*p[0]-6*p[1]+2*p[2])
	w.stepBH(n, 0)
	return w
}

type sumsBH struct {
	short  bool
	small  int64
	scaled wideBH
}

func (w *sumsBH) addBH(lo, hi int64, p [4]int64) {
	if p == ([4]int64{}) {
		return
	}
	if w.short {
		// Even 2*10^6 times all four power sums over 0..2047
		// is below 8.81*10^18. Each correction replaces the
		// baseline on a disjoint subset of those positions.
		n := hi - lo + 1
		t, b := n*(lo+hi)/2, lo*(lo-1)
		s2 := (t*(2*hi+1) + n*b) / 3
		w.small += p[0]*n + p[1]*t + p[2]*s2 + p[3]*(t*(t+b))
		return
	}
	var part wideBH
	switch {
	case p[1] == 0 && p[2] == 0 && p[3] == 0:
		part = startBH(12 * p[0])
		part.stepBH(hi-lo+1, 0)
	case lo == hi:
		part = startBH(12 * p[3])
		for i := 2; i >= 0; i-- {
			part.stepBH(lo, 12*p[i])
		}
	default:
		part = prefixBH(hi+1, p)
		if lo > 0 {
			prev := prefixBH(lo, p)
			var borrow uint64
			for i := range part {
				part[i], borrow = bits.Sub64(part[i], prev[i], borrow)
			}
		}
	}
	var carry uint64
	for i := range part {
		w.scaled[i], carry = bits.Add64(w.scaled[i], part[i], carry)
	}
}

func (w wideBH) finishBH() *big.Int {
	if x := int64(w[0]); w == startBH(x) {
		return big.NewInt(x / 12)
	}
	negative := w[3]>>63 != 0
	if negative {
		var borrow uint64
		for i := range w {
			w[i], borrow = bits.Sub64(0, w[i], borrow)
		}
	}
	// Divide directly into fresh result words, carrying a remainder below 12.
	var words [256 / bits.UintSize]big.Word
	var rem uint
	for i := len(words) - 1; i >= 0; i-- {
		offset := i * bits.UintSize
		digit := uint(w[offset/64] >> (offset % 64))
		q, r := bits.Div(rem, digit, 12)
		words[i], rem = big.Word(q), r
	}
	out := new(big.Int).SetBits(words[:])
	if negative {
		out.Neg(out)
	}
	return out
}

func rateBH(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	c, b, a := guard[0], guard[1], guard[2]
	// Complement by exchanging charges. For integral g, g<0 is
	// g+1<=0. Negating a <= test calls for the same unit adjustment.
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

	lo, hi := int64(1), int64(0)
	if n == 1 || a == 0 && b == 0 {
		if c == 0 || !equal && c < 0 {
			no = yes
		}
	} else if yes != no {
		lo, hi = bandBH(n, a, b, c, equal)
		if !equal && lo == 0 && hi == n-1 {
			no = yes
		}
	}

	total := sumsBH{short: n <= 2048}
	total.addBH(0, n-1, no)
	if lo <= hi && yes != no {
		for i := range yes {
			yes[i] -= no[i]
		}
		if equal && lo != hi {
			total.addBH(lo, lo, yes)
			total.addBH(hi, hi, yes)
		} else {
			total.addBH(lo, hi, yes)
		}
	}
	if total.short {
		return big.NewInt(total.small)
	}
	return total.scaled.finishBH()
}
