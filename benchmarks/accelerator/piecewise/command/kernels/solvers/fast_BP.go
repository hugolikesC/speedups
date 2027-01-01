package main

import (
	"math/big"
	"math/bits"
)

// Sum each additive charge over its own active spans. Unrelated thresholds
// never subdivide it. Harder products and wide arithmetic use the exact
// general solver, which still has the original tree and all parser cuts.
func fastBP(p *problem, tree *node) *big.Int {
	if p.length == 0 {
		return new(big.Int)
	}
	if p.length == 1 {
		return new(big.Int).Set(tree.value(big.NewInt(0)))
	}
	var total int64
	if tree.deg <= 1 && fastBPAdd(tree, nil, 0, p.length, 1, &total) {
		return big.NewInt(total)
	}
	return p.sum(tree)
}

// Keep scaled factors in the symmetric signed range so either sign is safe.
func fastBPMul(a, b int64) (int64, bool) {
	hi, lo := bits.Mul64(uint64(max(a, -a)), uint64(max(b, -b)))
	return a * b, hi == 0 && lo < 1<<63
}

// partner defers one multiplication until a conditional chooses its rate.
func fastBPAdd(v, partner *node, lo, hi, scale int64, total *int64) bool {
	if lo >= hi || scale == 0 {
		return true
	}
	if partner == nil && v.op == "*" {
		v, partner = v.left, v.right
	}
	if partner != nil {
		if partner.op == "int" || (v.op != "int" && v.op != "if") {
			v, partner = partner, v
		}
		if v.op == "int" {
			k, ok := fastBPMul(scale, v.c.Int64())
			return ok && fastBPAdd(partner, nil, lo, hi, k, total)
		}
		if v.op != "if" {
			return false
		}
	}
	switch v.op {
	case "+", "-":
		if !fastBPAdd(v.left, nil, lo, hi, scale, total) {
			return false
		}
		if v.op == "-" {
			scale = -scale
		}
		return fastBPAdd(v.right, nil, lo, hi, scale, total)
	case "if":
		return fastBPSplit(v, lo, hi, func(arm *node, l, h int64) bool {
			return fastBPAdd(arm, partner, l, h, scale, total)
		})
	}
	width := hi - lo
	var factor int64
	if v.op == "x" {
		factor = lo + hi - 1
		if width&1 == 0 {
			width /= 2
		} else {
			factor /= 2
		}
	} else {
		factor = v.c.Int64()
	}
	k, ok := fastBPMul(scale, factor)
	if !ok {
		return false
	}
	part, ok := fastBPMul(k, width)
	next := *total + part
	if !ok || (next^*total)&(next^part) < 0 {
		return false
	}
	*total = next
	return true
}

func fastBPSplit(v *node, lo, hi int64, visit func(*node, int64, int64) bool) bool {
	// Even after shifting c by one, b*b < 2^60 and |4ac| <= 2^61
	// for quadratics. Linear thresholds need only one signed division.
	ab, bb, cb := v.a.BitLen(), v.b.BitLen(), v.c.BitLen()
	if bb > 60 || cb > 60 || (ab != 0 && (bb > 30 || ab+cb > 59)) {
		return false
	}
	a, b, c := v.a.Int64(), v.b.Int64(), v.c.Int64()
	yes, no := v.left, v.right
	flip := a < 0 || (a == 0 && b < 0)
	if flip {
		a, b, c = -a, -b, -c
	}
	eq := v.test == "==" || v.test == "!="
	if eq {
		if v.test == "!=" {
			yes, no = no, yes
		}
	} else {
		// Reduce to <= 0, using P < 0 iff P+1 <= 0 on integers.
		swap := (v.test[0] == '>') != flip
		if swap {
			yes, no = no, yes
		}
		if (len(v.test) == 1) != swap {
			c++
		}
	}
	if a == 0 && b == 0 {
		if c == 0 || (!eq && c < 0) {
			return visit(yes, lo, hi)
		}
		return visit(no, lo, hi)
	}
	left, right, den := -c, -c, b
	if a != 0 {
		d := b*b - 4*a*c
		if d < 0 {
			return visit(no, lo, hi)
		}
		// Integer Newton iteration starts above the root.
		var s int64
		if d > 0 {
			s = 1 << ((bits.Len64(uint64(d)) + 1) / 2)
			for t := (s + d/s) / 2; t < s; t = (s + d/s) / 2 {
				s = t
			}
		}
		if eq && s*s != d {
			return visit(no, lo, hi)
		}
		left, right, den = -b-s, -b+s, 2*a
	}
	if eq {
		// Advancing lo also coalesces a double root or a linear test.
		for _, top := range [2]int64{left, right} {
			x := top / den
			if top%den == 0 && lo <= x && x < hi {
				if !visit(no, lo, x) || !visit(yes, x, x+1) {
					return false
				}
				lo = x + 1
			}
		}
		return visit(no, lo, hi)
	}
	// All indices are nonnegative. Only divide nonnegative numerators.
	if right < 0 {
		return visit(no, lo, hi)
	}
	start, end := lo, min(hi, right/den+1)
	if a != 0 && left > 0 {
		start = max(lo, (left+den-1)/den)
	}
	if start >= end {
		return visit(no, lo, hi)
	}
	return visit(no, lo, start) && visit(yes, start, end) && visit(no, end, hi)
}
