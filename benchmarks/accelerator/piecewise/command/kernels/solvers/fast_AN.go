package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Evaluate both endpoints and up to two adjacent interior points together.
// All predicates are constant between cuts, even when the values are not.
type fastANBlock struct {
	x            [4]int64
	m, widthBits int
	at, tmp      big.Int
}

func fastANValues(v *node, block *fastANBlock) ([4]int64, bool) {
	for v.op == "if" {
		x, k := block.x[0], block.widthBits
		var s int64
		if x == 0 {
			s = int64(v.c.Sign())
		} else if v.a.BitLen()+2*k <= 61 && v.b.BitLen()+k <= 61 && v.c.BitLen() <= 61 {
			// Each of the three terms has magnitude less than 2^61.
			s = (v.a.Int64()*x+v.b.Int64())*x + v.c.Int64()
		} else {
			t := &block.tmp
			t.Mul(v.a, block.at.SetInt64(x)).Add(t, v.b)
			s = int64(t.Mul(t, &block.at).Add(t, v.c).Sign())
		}
		var pass bool
		switch {
		case s < 0:
			pass = v.test == "<" || v.test == "<=" || v.test == "!="
		case s > 0:
			pass = v.test == ">" || v.test == ">=" || v.test == "!="
		default:
			pass = v.test == "==" || v.test == "<=" || v.test == ">="
		}
		if pass {
			v = v.left
		} else {
			v = v.right
		}
	}
	switch v.op {
	case "int":
		x := v.c.Int64()
		return [4]int64{x, x, x, x}, true
	case "x":
		return block.x, true
	}

	left, ok := fastANValues(v.left, block)
	if !ok {
		return left, false
	}
	right, ok := fastANValues(v.right, block)
	if !ok {
		return right, false
	}
	// Keep magnitudes at most 2^59. The base and change below combine
	// at most twelve signed copies before multiplying by width factors.
	for i := 0; i < block.m; i++ {
		a, b := left[i], right[i]
		var z int64
		switch v.op[0] {
		case '+':
			z = a + b
		case '-':
			z = a - b
		default:
			z = a * b
			// Neither input can be MinInt64, so division detects wrap.
			if a != 0 && z/a != b {
				return left, false
			}
		}
		if z < -(1<<59) || z > 1<<59 {
			return left, false
		}
		left[i] = z
	}
	return left, true
}

func fastAN(p *problem, tree *node) *big.Int {
	if p.length == 0 {
		return new(big.Int)
	}
	if tree.op == "int" {
		return new(big.Int).Mul(tree.c, big.NewInt(p.length))
	}
	// Four positions can be summed directly even above degree three.
	if tree.deg > 3 && p.length > 4 {
		return p.sum(tree)
	}
	slices.Sort(p.cuts)
	total := new(big.Int)
	var b fastANBlock
	b.widthBits = bits.Len64(uint64(p.length))
	// With N < 2^k, bound each part of the scaled mean by 2^(61-k).
	// The sum of widths is N, so the small accumulator stays below 2^62.
	maxBase := int64(1) << (61 - b.widthBits)
	maxChange := maxBase >> b.widthBits
	var small int64
	var factor big.Int
	lo := int64(0)
	for _, hi := range p.cuts {
		if hi == lo {
			continue
		}
		w := hi - lo
		b.m = int(min(w, int64(tree.deg+1)))
		b.x = [4]int64{lo, hi - 1, lo + 1, hi - 2}
		y, ok := fastANValues(tree, &b)
		if !ok {
			// A wide intermediate invalidates the small-sample path.
			// Restart with the original exact solver and the same cuts.
			return p.sum(tree)
		}

		// For a quadratic, 6 times the mean is
		// 4L + 2R + (w-1)(Lnext-L), by interpolation at 0, 1, w-1.
		// Adding the reflected rule cancels the odd cubic component.
		// For w <= 4 the full w-point rule simply sums every sample.
		var base, change int64
		switch b.m {
		case 1:
			base = 12 * y[0]
		case 2:
			base = 6 * (y[0] + y[1])
		case 3:
			base = 8*y[0] + 4*y[1]
			change = 2 * (y[2] - y[0])
		case 4:
			base = 6 * (y[0] + y[1])
			change = y[2] + y[3] - y[0] - y[1]
		}
		if -maxBase <= base && base <= maxBase && -maxChange <= change && change <= maxChange {
			small += w * (base + (w-1)*change)
		} else {
			t := b.tmp.SetInt64(base)
			if change != 0 {
				factor.SetInt64(w - 1)
				factor.Mul(&factor, b.at.SetInt64(change))
				t.Add(t, &factor)
			}
			t.Mul(t, factor.SetInt64(w))
			total.Add(total, t)
		}
		lo = hi
	}
	if total.Sign() == 0 {
		return total.SetInt64(small / 12)
	}
	total.Add(total, factor.SetInt64(small))
	return total.Quo(total, big.NewInt(12))
}
