package main

import (
	"math/big"
	"slices"
)

// Coefficients through the returned degree are live. Degree -1 means zero.
type fastAYPoly [9]big.Int

func fastAYMerge(p, q *fastAYPoly, d, e int, subtract bool) int {
	for i := 0; i <= e; i++ {
		if i > d {
			p[i].SetInt64(0)
		}
		if subtract {
			p[i].Sub(&p[i], &q[i])
		} else {
			p[i].Add(&p[i], &q[i])
		}
	}
	d = max(d, e)
	for d >= 0 && p[d].Sign() == 0 {
		d--
	}
	return d
}

func fastAYZero(t *node) bool { return t.op == "int" && t.c.Sign() == 0 }

// Select live arms once per span. No varying guard means no cuts matter.
func fastAYBuild(t *node, x *big.Int, p *fastAYPoly, varying *bool) int {
	for t.op == "if" {
		l, r := t.left, t.right
		if l.op == r.op && (l.op == "x" || l.op == "int" && l.c.Cmp(r.c) == 0) {
			t = l
			continue
		}
		s := t.c.Sign()
		if t.a.Sign() != 0 || t.b.Sign() != 0 {
			*varying = true
			if x.Sign() != 0 {
				v := &p[0]
				s = v.Mul(t.a, x).Add(v, t.b).Mul(v, x).Add(v, t.c).Sign()
			}
		}
		op := t.test
		if s < 0 && (op == "<" || op == "<=" || op == "!=") ||
			s > 0 && (op == ">" || op == ">=" || op == "!=") ||
			s == 0 && (op == "==" || op == "<=" || op == ">=") {
			t = l
		} else {
			t = r
		}
	}
	if fastAYZero(t) || t.op == "*" && (fastAYZero(t.left) || fastAYZero(t.right)) {
		return -1
	}
	if t.op == "int" {
		p[0].Set(t.c)
		return 0
	}
	if t.op == "x" {
		p[0].SetInt64(0)
		p[1].SetInt64(1)
		return 1
	}
	l, r := t.left, t.right
	if t.op == "*" && r.op == "if" && (fastAYZero(r.left) || fastAYZero(r.right)) {
		l, r = r, l
	}
	d := fastAYBuild(l, x, p, varying)
	if t.op == "*" && d < 0 {
		return -1
	}
	var q fastAYPoly
	e := fastAYBuild(r, x, &q, varying)
	if t.op != "*" {
		return fastAYMerge(p, &q, d, e, t.op == "-")
	}
	if e < 0 {
		return -1
	}
	// Descending convolution preserves all coefficients still needed.
	var term big.Int
	for k := d + e; k >= 0; k-- {
		i := min(k, d)
		p[k].Mul(&p[i], &q[k-i])
		for j := i - 1; j >= max(0, k-e); j-- {
			if p[j].Sign() != 0 && q[k-j].Sign() != 0 {
				p[k].Add(&p[k], term.Mul(&p[j], &q[k-j]))
			}
		}
	}
	return d + e
}

// Add the sum of p on [0,x). Rows are 2520 times the power sums,
// starting at x^1. Equivalently F_j(x+1)-F_j(x) = 2520*x^j.
func fastAYPrefix(total, x *big.Int, p *fastAYPoly, d int) {
	if d < 0 {
		return
	}
	var v, w, term big.Int
	if d == 0 {
		total.Add(total, v.Mul(x, &p[0]))
		return
	}
	if d == 1 {
		v.Mul(&p[1], w.SetInt64(x.Int64()-1))
		v.Add(&v, w.Lsh(&p[0], 1)).Mul(&v, x)
		total.Add(total, v.Rsh(&v, 1))
		return
	}
	weights := [9][9]int16{
		{2520},
		{-1260, 1260},
		{420, -1260, 840},
		{0, 630, -1260, 630},
		{-84, 0, 840, -1260, 504},
		{0, -210, 0, 1050, -1260, 420},
		{60, 0, -420, 0, 1260, -1260, 360},
		{0, 210, 0, -735, 0, 1470, -1260, 315},
		{-84, 0, 560, 0, -1176, 0, 1680, -1260, 280},
	}
	for i := d; i >= 0; i-- {
		for j := i; j <= d; j++ {
			if c := weights[j][i]; c != 0 && p[j].Sign() != 0 {
				v.Add(&v, term.Mul(&p[j], w.SetInt64(int64(c))))
			}
		}
		v.Mul(&v, x)
	}
	total.Add(total, v.Quo(&v, w.SetInt64(2520)))
}

func fastAY(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	if p.length <= 2 {
		for i := int64(0); i < p.length; i++ {
			total.Add(total, tree.value(big.NewInt(i)))
		}
		return total
	}
	prev, next := new(fastAYPoly), new(fastAYPoly)
	var x big.Int
	varying := false
	d := fastAYBuild(tree, &x, prev, &varying)
	if !varying || len(p.cuts) == 1 {
		fastAYPrefix(total, x.SetInt64(p.length), prev, d)
		return total
	}
	// Only changes contribute at cuts. Equal spans still need selection.
	slices.Sort(p.cuts)
	for _, hi := range p.cuts {
		if hi == x.Int64() {
			continue
		}
		x.SetInt64(hi)
		e := -1
		if hi < p.length {
			e = fastAYBuild(tree, &x, next, &varying)
		}
		change := fastAYMerge(prev, next, d, e, true)
		fastAYPrefix(total, &x, prev, change)
		prev, next, d = next, prev, e
	}
	return total
}
