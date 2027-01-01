package main

import (
	"math/big"
	"slices"
)

// Per-call state only for visited nodes. A guard can stay unchanged
// beyond the lifetime of the polynomial returned by its selected arm.
type fastBJState struct {
	left, right *fastBJState
	poly        []big.Int
	until, flip int
	take        bool
}

// The parser has already isolated every possible sign change. Stop at the
// parent's horizon. A guard may still inspect one point per unrelated cut.
func fastBJChoice(v *node, cuts []int64, i, end int) (bool, int) {
	op := v.test
	pass := [3]bool{op[0] == '<' || op == "!=", op == "==" || op == "<=" || op == ">=", op[0] == '>' || op == "!="}
	take := pass[v.c.Sign()+1]
	if v.a.Sign() == 0 && v.b.Sign() == 0 {
		return take, end
	}
	var t, x big.Int
	for j := max(1, i); j < end; j++ {
		x.SetInt64(cuts[j])
		t.Mul(v.a, &x).Add(&t, v.b).Mul(&t, &x).Add(&t, v.c)
		hit := pass[t.Sign()+1]
		if j == i {
			take = hit
		} else if hit != take {
			return take, j
		}
	}
	return take, end
}

func fastBJCombine(op string, a, b []big.Int) []big.Int {
	if op == "*" {
		c := make([]big.Int, len(a)+len(b)-1)
		var tmp big.Int
		for i := range a {
			for j := range b {
				if a[i].Sign() != 0 && b[j].Sign() != 0 {
					c[i+j].Add(&c[i+j], tmp.Mul(&a[i], &b[j]))
				}
			}
		}
		return c
	}
	c := make([]big.Int, max(len(a), len(b)))
	for i := range a {
		c[i].Set(&a[i])
	}
	for i := range b {
		if op == "+" {
			c[i].Add(&c[i], &b[i])
		} else {
			c[i].Sub(&c[i], &b[i])
		}
	}
	return c
}

// Each call returns immutable coefficients in increasing powers of x
// and the next cut index requiring work. Unchanged siblings are reused.
func fastBJRun(slot **fastBJState, v *node, cuts []int64, i, end int) ([]big.Int, int) {
	if *slot == nil {
		*slot = new(fastBJState)
	}
	h := *slot
	if i < h.until {
		return h.poly, min(h.until, end)
	}
	h.until = end
	switch v.op {
	case "int":
		h.poly = make([]big.Int, 1)
		h.poly[0].Set(v.c)
	case "x":
		h.poly = make([]big.Int, 2)
		h.poly[1].SetInt64(1)
	case "if":
		if i >= h.flip {
			h.take, h.flip = fastBJChoice(v, cuts, i, end)
		}
		child, arm := v.left, &h.left
		if !h.take {
			child, arm = v.right, &h.right
		}
		h.poly, h.until = fastBJRun(arm, child, cuts, i, min(end, h.flip))
	default:
		a, l := fastBJRun(&h.left, v.left, cuts, i, end)
		if v.op == "*" && len(a) == 1 && a[0].Sign() == 0 {
			h.poly, h.until = a, l
			break
		}
		b, r := fastBJRun(&h.right, v.right, cuts, i, end)
		h.poly, h.until = fastBJCombine(v.op, a, b), min(l, r)
	}
	return h.poly, h.until
}

// A piece [a,b) contributes its polynomial times the difference of power
// sums at b and a. At a shared endpoint only coefficient changes matter.
func fastBJCharge(total *big.Int, at int64, prev, next []big.Int) {
	size := max(len(prev), len(next))
	for size > 0 && size <= min(len(prev), len(next)) && prev[size-1].Cmp(&next[size-1]) == 0 {
		size--
	}
	var sums [9]big.Int
	var x, power, tmp, scale, delta big.Int
	x.SetInt64(at)
	power.SetInt64(1)
	for d := 0; d < size; d++ {
		// Telescope (x+1)^(d+1)-x^(d+1), remove lower moments
		// and divide exactly by d+1. The largest exponent is nine.
		power.Mul(&power, &x)
		s := sums[d].Set(&power)
		bin := int64(1)
		for k := 0; k < d; k++ {
			s.Sub(s, tmp.Mul(&sums[k], scale.SetInt64(bin)))
			bin = bin * int64(d+1-k) / int64(k+1)
		}
		if d > 0 {
			s.Quo(s, scale.SetInt64(int64(d+1)))
		}
		delta.SetInt64(0)
		if d < len(prev) {
			delta.Set(&prev[d])
		}
		if d < len(next) {
			delta.Sub(&delta, &next[d])
		}
		total.Add(total, tmp.Mul(&delta, s))
	}
}

func fastBJ(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	if p.length <= 2 {
		for i := int64(0); i < p.length; i++ {
			total.Add(total, tree.value(big.NewInt(i)))
		}
		return total
	}
	if len(p.cuts) == 1 && tree.deg <= 1 {
		if tree.deg == 1 {
			total.Add(tree.value(new(big.Int)), tree.value(big.NewInt(p.length-1)))
			return total.Mul(total, big.NewInt(p.length)).Rsh(total, 1)
		}
		return total.Mul(tree.value(new(big.Int)), big.NewInt(p.length))
	}
	cuts := make([]int64, len(p.cuts)+1)
	copy(cuts[1:], p.cuts)
	slices.Sort(cuts)
	cuts = slices.Compact(cuts)
	var state *fastBJState
	prev, i := fastBJRun(&state, tree, cuts, 0, len(cuts)-1)
	for i < len(cuts)-1 {
		poly, j := fastBJRun(&state, tree, cuts, i, len(cuts)-1)
		fastBJCharge(total, cuts[i], prev, poly)
		prev, i = poly, j
	}
	fastBJCharge(total, p.length, prev, nil)
	return total
}
