package main

import (
	"math/big"
	"slices"
)

type fastAEBranch struct {
	arm *node
	end int64
}

type fastAEWalk struct {
	cuts          []int64
	lo, hi        int64
	memo          map[*node]fastAEBranch
	x, probe, tmp big.Int
	moments       [9]big.Int
}

func fastAEArm(w *fastAEWalk, v *node, x int64) *node {
	s := v.c.Sign()
	if x != 0 {
		w.x.SetInt64(x)
		w.probe.Mul(v.a, &w.x).Add(&w.probe, v.b)
		w.tmp.Mul(&w.probe, &w.x).Add(&w.tmp, v.c)
		s = w.tmp.Sign()
	}
	op := v.test
	if (s < 0 && (op == "<" || op == "<=" || op == "!=")) ||
		(s == 0 && (op == "==" || op == "<=" || op == ">=")) ||
		(s > 0 && (op == ">" || op == ">=" || op == "!=")) {
		return v.left
	}
	return v.right
}

// Probe parser cuts only for reached tests. Cache each arm up to its first
// switch. A wide tree may still need all cuts per test, but no new roots.
func fastAEChoose(w *fastAEWalk, v *node) *node {
	if len(w.cuts) == 1 {
		return fastAEArm(w, v, w.lo)
	}
	b := w.memo[v]
	if b.end <= w.lo {
		b.arm = fastAEArm(w, v, w.lo)
		last := len(w.cuts) - 1
		b.end = w.cuts[last]
		for i, pos := range w.cuts[:last] {
			if (i == 0 || pos != w.cuts[i-1]) && fastAEArm(w, v, pos) != b.arm {
				b.end = pos
				break
			}
		}
		w.memo[v] = b
	}
	w.hi = min(w.hi, b.end)
	return b.arm
}

// Store coefficients in ascending order. Descending convolution preserves
// unread left coefficients so only the right operand needs another row.
func fastAEPoly(w *fastAEWalk, v *node, a []big.Int) int {
	for v.op == "if" {
		v = fastAEChoose(w, v)
	}
	switch v.op {
	case "x":
		a[0].SetInt64(0)
		a[1].SetInt64(1)
		return 1
	case "int":
		a[0].Set(v.c)
		return 0
	}
	i := fastAEPoly(w, v.left, a)
	if v.op == "*" && i == 0 && a[0].Sign() == 0 {
		return 0
	}
	b := a[v.deg+1:]
	j := fastAEPoly(w, v.right, b)
	if v.op == "*" {
		for k := i + j; k >= 0; k-- {
			if k <= i {
				a[k].Mul(&a[k], &b[0])
			} else {
				a[k].SetInt64(0)
			}
			for h := max(1, k-i); h <= min(k, j); h++ {
				w.tmp.Mul(&a[k-h], &b[h])
				a[k].Add(&a[k], &w.tmp)
			}
		}
		return i + j
	}
	for k := 0; k <= j; k++ {
		if k > i {
			a[k].SetInt64(0)
		}
		if v.op == "+" {
			a[k].Add(&a[k], &b[k])
		} else {
			a[k].Sub(&a[k], &b[k])
		}
	}
	return max(i, j)
}

// Telescoping (x+1)^(k+1) - x^(k+1) gives the kth power sum after
// subtracting lower moments and dividing exactly by k+1.
func fastAEAdd(w *fastAEWalk, total *big.Int, a []big.Int, d int) {
	w.tmp.Mul(&a[0], w.moments[0].SetInt64(w.hi-w.lo))
	total.Add(total, &w.tmp)
	if d == 0 {
		return
	}
	if d == 1 || w.hi-w.lo == 1 {
		w.tmp.Mul(&w.moments[0], w.x.SetInt64(w.lo+w.hi-1)).Rsh(&w.tmp, 1)
		// For a singleton the index sum equals x, so use Horner for higher powers.
		for k := d; k > 1; k-- {
			a[k-1].Add(&a[k-1], w.probe.Mul(&w.tmp, &a[k]))
		}
		total.Add(total, w.probe.Mul(&w.tmp, &a[1]))
		return
	}
	lo, hi := big.NewInt(w.lo), big.NewInt(w.hi)
	var low, high, scale big.Int
	low.Set(lo)
	high.Set(hi)
	for k := 1; k <= d; k++ {
		low.Mul(&low, lo)
		high.Mul(&high, hi)
		z := &w.moments[k]
		z.Sub(&high, &low).Sub(z, &w.moments[0])
		c := int64(k + 1)
		for j := 1; j < k; j++ {
			w.tmp.Mul(&w.moments[j], scale.SetInt64(c))
			z.Sub(z, &w.tmp)
			c = c * int64(k+1-j) / int64(j+1)
		}
		z.Quo(z, scale.SetInt64(int64(k+1)))
		total.Add(total, w.tmp.Mul(z, &a[k]))
	}
}

func fastAE(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	if p.length <= 2 {
		for x := int64(0); x < p.length; x++ {
			total.Add(total, tree.value(big.NewInt(x)))
		}
		return total
	}
	slices.Sort(p.cuts)
	w := fastAEWalk{cuts: p.cuts, memo: make(map[*node]fastAEBranch)}
	// One row per live right descent plus the root. Depth and the
	// number of leaves both bound the number of simultaneous rows.
	a := make([]big.Int, min(24, (p.count+1)/2)*(tree.deg+1))
	for w.lo < p.length {
		w.hi = p.length
		d := fastAEPoly(&w, tree, a)
		fastAEAdd(&w, total, a, d)
		w.lo = w.hi
		for len(w.cuts) > 1 && w.cuts[0] <= w.lo {
			w.cuts = w.cuts[1:]
		}
	}
	return total
}
