package main

import (
	"math/big"
	"slices"
)

// Each operand points to a literal, the shared index or an earlier result.
// Registers stay put for the whole call and reuse their integer storage.
type fastBHOp struct {
	left, right *big.Int
	out         big.Int
	op          byte
}

type fastBHPlan struct {
	x, guard  big.Int
	code      []fastBHOp
	used, top int
}

func fastBHApply(ins *fastBHOp) {
	switch ins.op {
	case '+':
		ins.out.Add(ins.left, ins.right)
	case '-':
		ins.out.Sub(ins.left, ins.right)
	case '*':
		ins.out.Mul(ins.left, ins.right)
	}
}

// The parser's cuts make every test constant throughout the segment.
// Select arms once, computing the first sample and its active degree.
func fastBHSelect(p *fastBHPlan, v *node) (*big.Int, int) {
	for v.op == "if" {
		t := v.test
		g := p.guard.Mul(v.a, &p.x)
		s := g.Add(g, v.b).Mul(g, &p.x).Add(g, v.c).Sign()
		if s < 0 && (t[0] == '<' || t == "!=") ||
			s > 0 && (t[0] == '>' || t == "!=") ||
			s == 0 && (t == "==" || t == "<=" || t == ">=") {
			v = v.left
		} else {
			v = v.right
		}
	}
	if v.op == "int" {
		return v.c, 0
	}
	if v.op == "x" {
		return &p.x, 1
	}
	a, da := fastBHSelect(p, v.left)
	if v.op == "*" && da == 0 && a.Sign() == 0 {
		return a, 0
	}
	b, db := fastBHSelect(p, v.right)
	d := max(da, db)
	if v.op == "*" {
		if db == 0 && b.Sign() == 0 {
			return b, 0
		}
		d = da + db
	}
	// Keep folded constants at the back, outside the replay loop.
	i := p.used
	if d == 0 {
		p.top--
		i = p.top
	} else {
		p.used++
	}
	ins := &p.code[i]
	ins.op, ins.left, ins.right = v.op[0], a, b
	fastBHApply(ins)
	return &ins.out, d
}

func fastBHRun(p *fastBHPlan, x int64) {
	p.x.SetInt64(x)
	for i := 0; i < p.used; i++ {
		fastBHApply(&p.code[i])
	}
}

func fastBH(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	switch {
	case p.length == 0:
		return total
	case p.length == 1:
		return total.Set(tree.value(new(big.Int)))
	case tree.op == "int":
		return total.Mul(tree.c, big.NewInt(p.length))
	case tree.op == "x":
		return total.Mul(big.NewInt(p.length), big.NewInt(p.length-1)).Rsh(total, 1)
	}
	slices.Sort(p.cuts)
	// The validated tree is binary, so at most count/2 nodes are operations.
	plan := fastBHPlan{code: make([]fastBHOp, p.count/2)}
	var c [5]big.Int
	var weight, tmp, factor big.Int
	lo := int64(0)
	for _, hi := range p.cuts {
		if hi == lo {
			continue
		}
		width := hi - lo
		h, odd := width/2, width&1
		left, right := hi-h-1, lo+h
		plan.x.SetInt64(left)
		plan.used, plan.top = 0, len(plan.code)
		value, degree := fastBHSelect(&plan, tree)
		lo = hi
		if degree == 0 || width == 1 || (degree == 1 && odd != 0) {
			total.Add(total, tmp.Mul(value, factor.SetInt64(width)))
			continue
		}
		// Even widths can require one extra sample. When every point
		// is needed (at most ten), skip interpolation and sum directly.
		last := int64(degree / 2)
		if width <= 2*(last+1) {
			total.Add(total, value)
			for x := hi - width; x < hi; x++ {
				if x != left {
					fastBHRun(&plan, x)
					total.Add(total, value)
				}
			}
			continue
		}
		// Symmetric pairs cancel odd powers about the center. Their sum
		// at radius i is a polynomial in i*(i+1-odd) of degree <= 4.
		c[0].Set(value)
		if odd == 0 {
			fastBHRun(&plan, right)
			c[0].Add(&c[0], value)
			weight.SetInt64(h)
		} else {
			weight.SetInt64(width)
		}
		total.Add(total, tmp.Mul(&c[0], &weight))
		if odd != 0 {
			c[0].Lsh(&c[0], 1) // The center is a doubled sample for interpolation.
		}

		// For j>0 use the triangular basis B_j(i) = C(i+j,2j)
		// plus C(i+j-1,2j) for odd widths. B_j(j)=1. Its sum over
		// pairs follows by the hockey-stick identity.
		for k := int64(1); k <= last; k++ {
			fastBHRun(&plan, left-k)
			c[k].Set(value)
			fastBHRun(&plan, right+k)
			c[k].Add(&c[k], value).Sub(&c[k], &c[0])
			basis := 1 + odd
			for j := int64(1); j < k; j++ {
				basis = basis * (k - j + 1) * (k + j - odd) / (2 * j * (2*j - 1))
				c[k].Sub(&c[k], tmp.Mul(&c[j], factor.SetInt64(basis)))
			}
			weight.Mul(&weight, factor.SetInt64(h+k))
			weight.Mul(&weight, factor.SetInt64(h-k+odd))
			weight.Quo(&weight, factor.SetInt64(2*k*(2*k+1)))
			total.Add(total, tmp.Mul(&c[k], &weight))
		}
	}
	return total
}
