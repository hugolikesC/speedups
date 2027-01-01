package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// A rate product is constant between cuts. Adding a linear charge still
// permits one exact midpoint evaluation per span, with no differences.
func fastBY(p *problem, tree *node) *big.Int {
	if p.length == 0 {
		return new(big.Int)
	}
	if tree.deg > 1 {
		return p.sum(tree)
	}
	slices.Sort(p.cuts)
	var low, high uint64
	var lo int64
	for _, hi := range p.cuts {
		if hi == lo {
			continue
		}
		width, scale := hi-lo, int64(1)
		mid := lo + hi - 1
		if tree.deg == 1 && width&1 == 0 {
			// The midpoint is a half integer. Double its value and
			// compensate by halving the number of copies.
			scale, width = 2, width/2
		} else {
			mid /= 2
		}
		span := fastBYSpan{lo, bits.Len64(uint64(lo)), mid}
		rate, ok := fastBYRate(tree, &span, scale)
		if !ok {
			// A large product or sum needs the arbitrary-precision path.
			return p.sum(tree)
		}

		// Total magnitude is below 2^62 * 10^15. Correct the unsigned
		// product's high word for a negative rate in two's complement.
		h, l := bits.Mul64(uint64(rate), uint64(width))
		if rate < 0 {
			h -= uint64(width)
		}
		var carry uint64
		low, carry = bits.Add64(low, l, 0)
		high += h + carry
		lo = hi
	}
	if int64(high) == int64(low)>>63 {
		return big.NewInt(int64(low))
	}
	top := big.NewInt(int64(high))
	return top.Lsh(top, 64).Add(top, new(big.Int).SetUint64(low))
}

type fastBYSpan struct {
	start int64
	nbits int
	mid   int64
}

// Return scale times the value at the midpoint. Conditions must use an
// actual integer in the span, since cuts certify only integer signs.
func fastBYRate(v *node, s *fastBYSpan, scale int64) (int64, bool) {
	for v.op == "if" {
		if fastBYPass(v, s) {
			v = v.left
		} else {
			v = v.right
		}
	}
	switch v.op {
	case "int":
		return scale * v.c.Int64(), true
	case "x":
		return s.mid, true
	}

	// A product has at least one constant operand. Apply scale once,
	// keeping it on the variable side if present.
	ls, rs := scale, scale
	if v.op == "*" {
		if v.left.deg == 0 {
			ls = 1
		} else {
			rs = 1
		}
	}
	a, ok := fastBYRate(v.left, s, ls)
	if !ok || (a == 0 && v.op == "*") {
		return 0, ok
	}
	b, ok := fastBYRate(v.right, s, rs)
	if !ok {
		return 0, false
	}

	// Keep each magnitude below 2^62 so additions and subtractions fit.
	switch v.op {
	case "*":
		if fastBYBits(a)+fastBYBits(b) > 62 {
			return 0, false
		}
		return a * b, true
	case "+":
		a += b
	default:
		a -= b
	}
	return a, a > -(1<<62) && a < 1<<62
}

func fastBYBits(x int64) int {
	if x < 0 {
		x = -x
	}
	return bits.Len64(uint64(x))
}

func fastBYPass(v *node, s *fastBYSpan) bool {
	x := s.start
	var y int64
	// Only the sign matters. Horner fits if each term is below 2^61.
	if x == 0 {
		y = int64(v.c.Sign())
	} else if (v.a.Sign() == 0 || v.a.BitLen()+2*s.nbits <= 61) &&
		v.b.BitLen()+s.nbits <= 61 && v.c.BitLen() <= 61 {
		y = (v.a.Int64()*x+v.b.Int64())*x + v.c.Int64()
	} else {
		var t big.Int
		z := big.NewInt(x)
		y = int64(t.Mul(v.a, z).Add(&t, v.b).Mul(&t, z).Add(&t, v.c).Sign())
	}
	switch v.test {
	case "<":
		return y < 0
	case "<=":
		return y <= 0
	case ">":
		return y > 0
	case ">=":
		return y >= 0
	case "==":
		return y == 0
	default:
		return y != 0
	}
}
