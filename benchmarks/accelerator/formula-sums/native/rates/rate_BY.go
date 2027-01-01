package main

import (
	"math"
	"math/big"
	"math/bits"
)

// rootBY returns floor(sqrt(b²-4ac)) and whether the square is exact.
// A negative discriminant gets -1. Even after a strict test shifts c
// by one, the absolute discriminant is below 2^105.
func rootBY(a, b, c int64) (int64, bool) {
	u := uint64(max(b, -b))
	if c == 0 {
		return int64(u), true
	}
	hi, lo := bits.Mul64(u, u)
	h, l := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var carry uint64
	if c < 0 {
		lo, carry = bits.Add64(lo, l, 0)
		hi += h + carry
	} else {
		lo, carry = bits.Sub64(lo, l, 0)
		hi, carry = bits.Sub64(hi, h, carry)
		if carry != 0 {
			return -1, false
		}
	}

	// Floating point supplies only a trial. The exact remainder must
	// be in [0,2r]. Try the adjacent integer first, then bisect.
	r := uint64(math.Sqrt(float64(hi)*(1<<64) + float64(lo)))
	lower, upper := uint64(0), uint64(1<<53)
	for first := true; ; first = false {
		sh, sl := bits.Mul64(r, r)
		rl, borrow := bits.Sub64(lo, sl, 0)
		rh, borrow := bits.Sub64(hi, sh, borrow)
		if borrow != 0 {
			upper = r - 1
			r = upper
		} else if rh == 0 && rl <= 2*r {
			return int64(r), rl == 0
		} else {
			lower = r + 1
			r = lower
		}
		if !first {
			r = (lower + upper) / 2
		}
	}
}

// Endpoints are inclusive. With equality, only the endpoints count.
// The leading nonzero coefficient is positive and the guard varies.
func intervalBY(n, a, b, c int64, equal bool) (int64, int64) {
	if c > 0 && a+b >= 0 { // Already positive and nondecreasing.
		return 1, 0
	}
	if a == 0 {
		last := -c / b
		if equal {
			if last >= n || c%b != 0 {
				return 1, 0
			}
			return last, last
		}
		return 0, min(last, n-1)
	}
	// Completing the square gives |2ax+b| <= floor(sqrt(b²-4ac)).
	root, square := rootBY(a, b, c)
	if root < 0 || equal && !square {
		return 1, 0
	}
	left, right, d := -b-root, -b+root, 2*a
	if right < 0 {
		return 1, 0
	}
	if equal {
		lo, hi := n, int64(-1)
		for _, v := range [2]int64{left, right} {
			if v >= 0 && v%d == 0 && v/d < n {
				lo, hi = min(lo, v/d), v/d
			}
		}
		return lo, hi
	}
	return max(0, (left+d-1)/d), min(n-1, right/d)
}

// Keep twelve times the total in four two's-complement words. A
// coefficient difference is at most 2*10^6. Each scaled prefix and
// its Horner intermediates are below 10^68, so even three of them
// fit in 228 magnitude bits. Unsigned limb arithmetic is modulo 2^256.
type amountBY [4]uint64

func signedBY(v int64) amountBY {
	sign := uint64(v >> 63)
	return amountBY{uint64(v), sign, sign, sign}
}

func (z *amountBY) addBY(w amountBY) {
	var carry uint64
	for i, v := range w {
		z[i], carry = bits.Add64(z[i], v, carry)
	}
}

func (z amountBY) negBY() amountBY {
	var borrow uint64
	for i, v := range z {
		z[i], borrow = bits.Sub64(0, v, borrow)
	}
	return z
}

// One Horner step, multiplying by a nonnegative index and adding
// a sign-extended small coefficient.
func (z *amountBY) stepBY(x uint64, b int64) {
	h0, l0 := bits.Mul64(z[0], x)
	h1, l1 := bits.Mul64(z[1], x)
	h2, l2 := bits.Mul64(z[2], x)
	l1, k := bits.Add64(l1, h0, 0)
	l2, k = bits.Add64(l2, h1, k)
	l3 := z[3]*x + h2 + k
	sign := uint64(b >> 63)
	z[0], k = bits.Add64(l0, uint64(b), 0)
	z[1], k = bits.Add64(l1, sign, k)
	z[2], k = bits.Add64(l2, sign, k)
	z[3] = l3 + sign + k
}

// Summing the first four powers on [0,n) and factoring out n gives
// 12*S = n*(12c0 + (n-1)*(6c1 - 2c2 + n*(4c2 + (n-1)*3c3))).
func prefixBY(n int64, c [4]int64) amountBY {
	if n == 0 || c == [4]int64{} {
		return amountBY{}
	}
	a, b, d, e := 12*c[0], 6*c[1]-2*c[2], 4*c[2], 3*c[3]
	if n <= 1000 {
		// Absolute bound using n for every factor is below 6.01*10^18.
		return signedBY(n * (a + (n-1)*(b+n*(d+(n-1)*e))))
	}
	z := signedBY(e)
	z.stepBY(uint64(n-1), d)
	z.stepBY(uint64(n), b)
	z.stepBY(uint64(n-1), a)
	z.stepBY(uint64(n), 0)
	return z
}

func pointBY(x int64, c [4]int64) amountBY {
	if x <= 1000 {
		return signedBY(12 * (c[0] + x*(c[1]+x*(c[2]+x*c[3]))))
	}
	z := signedBY(12 * c[3])
	z.stepBY(uint64(x), 12*c[2])
	z.stepBY(uint64(x), 12*c[1])
	z.stepBY(uint64(x), 12*c[0])
	return z
}

func (z amountBY) resultBY() *big.Int {
	v := int64(z[0])
	s := uint64(v >> 63)
	if z[1] == s && z[2] == s && z[3] == s {
		return big.NewInt(v / 12)
	}
	neg := z[3]>>63 != 0
	if neg {
		z = z.negBY()
	}
	// Long division by 12 with rem*2^64 + w = 12*q*rem + 4*rem + w.
	const q = ^uint64(0) / 12
	var rem uint64
	for i := 3; i >= 0; i-- {
		w := z[i]
		t := w%12 + 4*rem
		z[i], rem = w/12+q*rem+t/12, t%12
	}
	var limbs [256 / bits.UintSize]big.Word
	for i, w := range z {
		if bits.UintSize == 64 {
			limbs[i] = big.Word(w)
		} else {
			limbs[2*i], limbs[2*i+1] = big.Word(w), big.Word(w>>32)
		}
	}
	out := new(big.Int).SetBits(limbs[:])
	if neg {
		out.Neg(out)
	}
	return out
}

func rateBY(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	c, b, a := guard[0], guard[1], guard[2]
	below := op == "<" || op == "<=" || op == "!="
	above := op == ">" || op == ">=" || op == "!="
	tie := op == "==" || op == "<=" || op == ">="
	if a < 0 || a == 0 && b < 0 {
		a, b, c = -a, -b, -c
		below, above = above, below
	}
	// Use the positive side as the baseline. The other charge now
	// applies at zeros only or throughout one nonpositive interval.
	equal := below == above
	if above {
		yes, no = no, yes
	}
	if !equal && tie == above { // Integer g < 0 is equivalent to g+1 <= 0.
		c++
	}
	if n == 1 || a == 0 && b == 0 || yes == no {
		if c > 0 || equal && c < 0 {
			yes = no
		}
		return prefixBY(n, yes).resultBY()
	}
	lo, hi := intervalBY(n, a, b, c, equal)
	if lo > hi {
		return prefixBY(n, no).resultBY()
	}
	if lo == 0 && hi == n-1 && (!equal || n == 2) {
		return prefixBY(n, yes).resultBY()
	}
	if !equal && hi == n-1 && lo < hi { // Use the complementary prefix to save one sum.
		yes, no, lo, hi = no, yes, 0, lo-1
	}
	total := prefixBY(n, no)
	for i, v := range no {
		yes[i] -= v
	}
	if equal || lo == hi {
		total.addBY(pointBY(lo, yes))
		if hi != lo {
			total.addBY(pointBY(hi, yes))
		}
	} else {
		total.addBY(prefixBY(hi+1, yes))
		if lo > 0 {
			total.addBY(prefixBY(lo, yes).negBY())
		}
	}
	return total.resultBY()
}
