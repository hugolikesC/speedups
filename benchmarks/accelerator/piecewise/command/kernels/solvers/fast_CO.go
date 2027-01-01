package main

import (
	"math/big"
	"slices"
)

// Each half-open interval between cuts has fixed branch choices.
// Expand only the selected branches around x = center + z.
// The left child occupies the output cells. The right uses the next block.
func fastCOExpand(v *node, center *big.Int, buf []big.Int) int {
	for v.op == "if" {
		t := &buf[0]
		t.Mul(v.a, center).Add(t, v.b).Mul(t, center).Add(t, v.c)
		s := t.Sign()
		op := v.test
		pass := s < 0 && (op == "<" || op == "<=" || op == "!=") ||
			s == 0 && (op == "==" || op == "<=" || op == ">=") ||
			s > 0 && (op == ">" || op == ">=" || op == "!=")
		if pass {
			v = v.left
		} else {
			v = v.right
		}
	}
	if v.op == "int" {
		buf[0].Set(v.c)
		return 0
	}
	if v.op == "x" {
		buf[0].Set(center)
		buf[1].SetInt64(1)
		return 1
	}
	d := fastCOExpand(v.left, center, buf)
	if d == 0 && v.op == "*" && buf[0].Sign() == 0 {
		return 0
	}
	right := buf[v.deg+1:]
	e := fastCOExpand(v.right, center, right)
	if v.op != "*" {
		for j := 0; j <= e; j++ {
			if j > d {
				buf[j].SetInt64(0)
			}
			if v.op == "+" {
				buf[j].Add(&buf[j], &right[j])
			} else {
				buf[j].Sub(&buf[j], &right[j])
			}
		}
		return max(d, e)
	}

	// Descending convolution preserves every unread left coefficient.
	// The first row initializes all slots above the original degree.
	var term big.Int
	for i := d; i >= 0; i-- {
		for j := e; j > 0; j-- {
			dst := &buf[i+j]
			if i == d {
				dst.Mul(&buf[i], &right[j])
			} else {
				dst.Add(dst, term.Mul(&buf[i], &right[j]))
			}
		}
		buf[i].Mul(&buf[i], &right[0])
	}
	return d + e
}

func fastCOPiece(total *big.Int, tree *node, lo, width int64, buf []big.Int) {
	r := (width - 1) / 2
	degree := fastCOExpand(tree, big.NewInt(lo+r), buf)
	var t, u, scale big.Int
	if degree == 0 {
		total.Add(total, t.Mul(&buf[0], big.NewInt(width)))
		return
	}
	// An even width leaves one unpaired point on the right.
	if width%2 == 0 {
		t.Set(&buf[degree])
		step := big.NewInt(r + 1)
		for j := degree - 1; j >= 0; j-- {
			t.Mul(&t, step).Add(&t, &buf[j])
		}
		total.Add(total, &t)
	}
	// On [-r,r] all odd powers cancel. For k=2,4,6,8 the sum of
	// z^k is (2r+1)*u*P(u)/denominator with u=r*(r+1).
	// Each row gives the denominator then P in ascending order.
	// These formulas vanish at r=0 and increase by 2*r^k at each step.
	scale.SetInt64(2*r + 1)
	total.Add(total, t.Mul(&buf[0], &scale))
	if degree < 2 {
		return
	}
	u.Mul(big.NewInt(r), big.NewInt(r+1))
	scale.Mul(&scale, &u)
	for i, row := range [4][5]int64{
		{3, 1}, {15, -1, 3}, {21, 1, -3, 3}, {45, -3, 9, -10, 5},
	} {
		k := 2*i + 2
		if k > degree {
			break
		}
		if buf[k].Sign() == 0 {
			continue
		}
		t.SetInt64(row[i+1])
		for j := i; j > 0; j-- {
			t.Mul(&t, &u).Add(&t, big.NewInt(row[j]))
		}
		t.Mul(&t, &scale).Quo(&t, big.NewInt(row[0]))
		total.Add(total, t.Mul(&t, &buf[k]))
	}
}

func fastCO(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	if p.length <= 2 {
		for x := int64(0); x < p.length; x++ {
			total.Add(total, tree.value(big.NewInt(x)))
		}
		return total
	}
	slices.Sort(p.cuts)
	var buf []big.Int
	var value big.Int
	lo := int64(0)
	for _, hi := range p.cuts {
		width := hi - lo
		if width == 0 {
			continue
		}
		switch {
		case width == 1:
			total.Add(total, tree.value(big.NewInt(lo)))
		case tree.deg <= 1:
			// The mean of a line equals its middle value or middle pair mean.
			mid := lo + width/2
			value.Set(tree.value(big.NewInt(mid)))
			if tree.deg == 1 && width%2 == 0 {
				value.Add(&value, tree.value(big.NewInt(mid-1)))
				width /= 2
			}
			total.Add(total, value.Mul(&value, big.NewInt(width)))
		case width <= 3:
			// Direct work is capped. This repeats tests but needs no expansion.
			for i := lo; i < hi; i++ {
				total.Add(total, tree.value(big.NewInt(i)))
			}
		default:
			if buf == nil {
				// One block per pending right child, bounded by validated depth.
				buf = make([]big.Int, (tree.deg+1)*min(24, (p.count+1)/2))
			}
			fastCOPiece(total, tree, lo, width, buf)
		}
		lo = hi
	}
	return total
}
