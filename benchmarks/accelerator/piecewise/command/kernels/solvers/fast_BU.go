package main

import (
	"math/big"
	"slices"
)

// fastBU uses direct evaluation for at most three positions. Wider pieces
// use powers about an integer midpoint, where all paired odd powers cancel.
func fastBU(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	if p.length <= 3 {
		for i := int64(0); i < p.length; i++ {
			total.Add(total, tree.value(big.NewInt(i)))
		}
		return total
	}
	if tree.op == "int" {
		return total.Mul(tree.c, big.NewInt(p.length))
	}
	if tree.op == "x" {
		total.Mul(big.NewInt(p.length), big.NewInt(p.length-1))
		return total.Rsh(total, 1)
	}
	return fastBUIntervals(p, tree, total)
}

// Slots 0..8 hold coefficients in ascending order. Slot 9 is scratch.
// One row per live right operand suffices at the validated depth limit.
type fastBURow [10]big.Int

func fastBUExpand(v *node, mid *big.Int, rows []fastBURow) int {
	a := &rows[0]
	// The parser's cuts guarantee a fixed branch over the entire piece.
	for v.op == "if" {
		t := &a[0]
		t.Mul(v.a, mid).Add(t, v.b).Mul(t, mid).Add(t, v.c)
		sign := t.Sign()
		var yes bool
		switch v.test {
		case "<":
			yes = sign < 0
		case "<=":
			yes = sign <= 0
		case "==":
			yes = sign == 0
		case "!=":
			yes = sign != 0
		case ">=":
			yes = sign >= 0
		case ">":
			yes = sign > 0
		}
		if yes {
			v = v.left
		} else {
			v = v.right
		}
	}
	if v.op == "int" {
		a[0].Set(v.c)
		return 0
	}
	if v.op == "x" {
		a[0].Set(mid)
		a[1].SetInt64(1)
		return 1
	}
	l := fastBUExpand(v.left, mid, rows)
	if v.op == "*" && l == 0 && a[0].Sign() == 0 {
		return 0
	}
	r := fastBUExpand(v.right, mid, rows[1:])
	b := &rows[1]
	if v.op != "*" {
		for i := 0; i <= r; i++ {
			if i > l {
				a[i].SetInt64(0)
			}
			if v.op == "+" {
				a[i].Add(&a[i], &b[i])
			} else {
				a[i].Sub(&a[i], &b[i])
			}
		}
		return max(l, r)
	}
	// Descending convolution still has every lower left coefficient intact.
	for i := l + r; i >= 0; i-- {
		if i <= l {
			a[i].Mul(&a[i], &b[0])
		} else {
			a[i].SetInt64(0)
		}
		for j := max(1, i-l); j <= min(i, r); j++ {
			a[9].Mul(&a[i-j], &b[j])
			a[i].Add(&a[i], &a[9])
		}
	}
	return l + r
}

func fastBUIntervals(p *problem, tree *node, total *big.Int) *big.Int {
	slices.Sort(p.cuts)
	var rows [24]fastBURow
	a := &rows[0]
	var mid, q, factor, term, value, scaled big.Int
	// Rows for powers 2, 4, 6 and 8 give 315 times the mean on -h..h
	// in ascending powers of q = h(h+1), starting at q^1. Multiplying
	// by 2h+1 yields twice the scaled power sum from 1 through h.
	weights := [4][4]int64{{105}, {-21, 63}, {15, -45, 45}, {-21, 63, -70, 35}}
	lo := int64(0)
	for _, hi := range p.cuts {
		width := hi - lo
		if width <= 2 {
			for ; lo < hi; lo++ {
				total.Add(total, tree.value(mid.SetInt64(lo)))
			}
			continue
		}
		h := (width - 1) / 2
		mid.SetInt64(lo + h)
		lo = hi
		d := fastBUExpand(tree, &mid, rows[:])
		for d > 0 && a[d].Sign() == 0 {
			d--
		}
		total.Add(total, term.Mul(&a[0], factor.SetInt64(width)))
		if d == 0 {
			continue
		}
		// Even width leaves one unpaired point at offset h+1.
		// Its constant term was already counted with the full width.
		if width%2 == 0 {
			factor.SetInt64(h + 1)
			value.Set(&a[d])
			for i := d - 1; i > 0; i-- {
				value.Mul(&value, &factor).Add(&value, &a[i])
			}
			total.Add(total, value.Mul(&value, &factor))
		}
		if d < 2 {
			continue
		}
		// Combine the even moments before evaluating in q. All intervals
		// share one final exact division. Dense products still cost O(d²).
		q.SetInt64(h)
		q.Mul(&q, factor.SetInt64(h+1))
		value.SetInt64(0)
		for i := d/2 - 1; i >= 0; i-- {
			for j := i; j < d/2; j++ {
				term.Mul(&a[2*j+2], factor.SetInt64(weights[j][i]))
				value.Add(&value, &term)
			}
			value.Mul(&value, &q)
		}
		scaled.Add(&scaled, value.Mul(&value, factor.SetInt64(2*h+1)))
	}
	if scaled.Sign() != 0 {
		total.Add(total, scaled.Quo(&scaled, big.NewInt(315)))
	}
	return total
}
