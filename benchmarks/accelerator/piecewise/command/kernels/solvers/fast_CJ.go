package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Integrate additive terms separately, keeping consecutive cuts together
// whenever they select the same arm. No new roots or coefficient tables.
func fastCJ(p *problem, tree *node) *big.Int {
	// At most nine direct samples when interpolation would need them all.
	if p.length <= max(2, int64(tree.deg+1)) {
		out := new(big.Int)
		for x := int64(0); x < p.length; x++ {
			out.Add(out, tree.value(big.NewInt(x)))
		}
		return out
	}
	// The symmetric integration rule below is exact through degree three.
	if tree.deg > 3 {
		return p.sum(tree)
	}
	if len(p.cuts) == 1 {
		return fastCJSpan(tree, 0, p.length)
	}
	cuts := make([]int64, len(p.cuts)+1)
	copy(cuts[1:], p.cuts)
	slices.Sort(cuts)
	return fastCJParts(tree, slices.Compact(cuts))
}

func fastCJFixed(v *node) bool {
	return v.left == nil || v.op != "if" && fastCJFixed(v.left) && fastCJFixed(v.right)
}

func fastCJParts(v *node, cuts []int64) *big.Int {
	lo, hi := cuts[0], cuts[len(cuts)-1]
	if len(cuts) == 2 || v.left == nil {
		return fastCJSpan(v, lo, hi)
	}
	switch v.op {
	case "+", "-":
		a, b := fastCJParts(v.left, cuts), fastCJParts(v.right, cuts)
		if v.op == "+" {
			return a.Add(a, b)
		}
		return a.Sub(a, b)
	case "if":
		return fastCJChoice(v, cuts)
	}
	a, b := v.left, v.right
	if b.op == "int" {
		a, b = b, a
	}
	if a.op == "int" {
		if a.c.Sign() == 0 {
			return new(big.Int)
		}
		z := fastCJParts(b, cuts)
		return z.Mul(z, a.c)
	}
	// A product without tests ignores all cuts introduced by other terms.
	if fastCJFixed(v) {
		return fastCJSpan(v, lo, hi)
	}
	// When a factor is a conditional, pull the choice above the product.
	if b.op == "if" {
		a, b = b, a
	}
	if a.op == "if" {
		branch := *a
		branch.left = &node{op: "*", left: a.left, right: b, deg: a.left.deg + b.deg}
		branch.right = &node{op: "*", left: a.right, right: b, deg: a.right.deg + b.deg}
		return fastCJChoice(&branch, cuts)
	}
	// Interleaved products of sums still need the union of cuts.
	out := new(big.Int)
	for i, end := range cuts[1:] {
		out.Add(out, fastCJSpan(v, cuts[i], end))
	}
	return out
}

// Many unrelated conditions can still require a sign check at every cut.
func fastCJChoice(v *node, cuts []int64) *big.Int {
	// Three signed terms below 2^61 cannot overflow. Use the absolute
	// bound at the final index, and reuse large scratch words otherwise.
	d := bits.Len64(uint64(cuts[len(cuts)-1] - 1))
	small := (v.a.Sign() == 0 || v.a.BitLen()+2*d <= 61) &&
		(v.b.Sign() == 0 || v.b.BitLen()+d <= 61) && v.c.BitLen() <= 61
	var a, b, c int64
	if small {
		a, b, c = v.a.Int64(), v.b.Int64(), v.c.Int64()
	}
	var z, ix big.Int
	pick := func(x int64) *node {
		var s int64
		if small {
			s = (a*x+b)*x + c
		} else if x == 0 {
			s = int64(v.c.Sign())
		} else {
			ix.SetInt64(x)
			z.Mul(v.a, &ix).Add(&z, v.b).Mul(&z, &ix).Add(&z, v.c)
			s = int64(z.Sign())
		}
		t := v.test
		if s < 0 && (t == "<" || t == "<=" || t == "!=") ||
			s == 0 && (t == "==" || t == "<=" || t == ">=") ||
			s > 0 && (t == ">" || t == ">=" || t == "!=") {
			return v.left
		}
		return v.right
	}
	arm, start := pick(cuts[0]), 0
	if v.a.Sign() == 0 && v.b.Sign() == 0 {
		return fastCJParts(arm, cuts)
	}
	var total big.Int
	for i := 1; i+1 < len(cuts); i++ {
		next := pick(cuts[i])
		if arm != next {
			total.Add(&total, fastCJParts(arm, cuts[start:i+1]))
			arm, start = next, i
		}
	}
	rest := fastCJParts(arm, cuts[start:])
	return rest.Add(rest, &total)
}

func fastCJSpan(v *node, lo, hi int64) *big.Int {
	// The selected polynomial is fixed throughout [lo, hi).
	w := hi - lo
	var x big.Int
	z := new(big.Int).Set(v.value(x.SetInt64(lo)))
	if w <= int64(v.deg+1) {
		for i := lo + 1; i < hi; i++ {
			z.Add(z, v.value(x.SetInt64(i)))
		}
		return z
	}
	if v.deg == 0 {
		return z.Mul(z, big.NewInt(w))
	}
	// Exact quadratic weights at offsets 0, 1 and w-1 match sums of 1,x,x².
	if v.deg == 2 {
		var part big.Int
		part.Mul(v.value(x.SetInt64(lo+1)), big.NewInt(w-1))
		z.Mul(z, big.NewInt(5-w)).Add(z, &part)
		part.Lsh(v.value(x.SetInt64(hi-1)), 1)
		z.Add(z, &part).Mul(z, big.NewInt(w))
		return z.Quo(z, big.NewInt(6))
	}
	z.Add(z, v.value(x.SetInt64(hi-1)))
	if v.deg == 1 {
		return z.Mul(z, big.NewInt(w)).Rsh(z, 1)
	}
	// For a cubic, f(lo+j)+f(hi-1-j) equals A+B*j*(w-1-j).
	// At j=1 this is A+B*(w-2). Summing yields
	// w*((7-w)*A + (w-1)*(A+B*(w-2)))/12.
	var inner big.Int
	inner.Set(v.value(x.SetInt64(lo + 1)))
	inner.Add(&inner, v.value(x.SetInt64(hi-2)))
	z.Mul(z, big.NewInt(7-w))
	inner.Mul(&inner, big.NewInt(w-1))
	z.Add(z, &inner).Mul(z, big.NewInt(w))
	return z.Quo(z, big.NewInt(12))
}
