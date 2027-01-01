package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Reuse scratch storage for large comparisons and prefix sums within one call.
type fastCIWork struct {
	x                         int64
	width                     int
	arg, product, value, term big.Int
}

func fastCIChoose(v *node, w *fastCIWork) bool {
	var s int64
	switch {
	case w.x == 0:
		s = int64(v.c.Sign())
	case (v.a.Sign() == 0 || v.a.BitLen()+2*w.width <= 61) &&
		v.b.BitLen()+w.width <= 61 && v.c.BitLen() <= 61:
		// Each monomial has magnitude below 2^61, including both signs.
		s = (v.a.Int64()*w.x+v.b.Int64())*w.x + v.c.Int64()
	default:
		w.arg.SetInt64(w.x)
		w.product.Mul(v.a, &w.arg)
		w.value.Add(&w.product, v.b)
		w.product.Mul(&w.value, &w.arg)
		w.value.Add(&w.product, v.c)
		s = int64(w.value.Sign())
	}
	if s < 0 {
		return v.test == "<" || v.test == "<=" || v.test == "!="
	}
	if s > 0 {
		return v.test == ">" || v.test == ">=" || v.test == "!="
	}
	return v.test == "==" || v.test == "<=" || v.test == ">="
}

// One guard selection per interval. Capping coefficients at 10^9 keeps
// all nine products of a convolution within a combined magnitude of 9*10^18.
func fastCIExpand(v *node, w *fastCIWork, out *[9]int64) bool {
	for v.op == "if" {
		if fastCIChoose(v, w) {
			v = v.left
		} else {
			v = v.right
		}
	}
	if v.op == "int" {
		out[0] = v.c.Int64()
		return true
	}
	if v.op == "x" {
		out[1] = 1
		return true
	}
	var right [9]int64
	if !fastCIExpand(v.left, w, out) || !fastCIExpand(v.right, w, &right) {
		return false
	}
	// Descending order preserves every left coefficient still needed.
	for i := v.deg; i >= 0; i-- {
		z := out[i]
		switch v.op {
		case "+":
			z += right[i]
		case "-":
			z -= right[i]
		default:
			z = 0
			for j := max(0, i-v.right.deg); j <= min(i, v.left.deg); j++ {
				z += out[j] * right[i-j]
			}
		}
		if z < -1_000_000_000 || z > 1_000_000_000 {
			return false
		}
		out[i] = z
	}
	return true
}

// Add 2520 times the sum of polynomial c on [0,x). These power sums
// satisfy F(0)=0 and F(x+1)-F(x)=2520*c(x). Each input coefficient is
// a difference bounded by 2*10^9, so every transformed coefficient fits.
func fastCIPrefix(w *fastCIWork, total *big.Int, c *[9]int64, d int) {
	a := [9]int64{
		2520*c[0] - 1260*c[1] + 420*c[2] - 84*c[4] + 60*c[6] - 84*c[8],
		1260*c[1] - 1260*c[2] + 630*c[3] - 210*c[5] + 210*c[7],
		840*c[2] - 1260*c[3] + 840*c[4] - 420*c[6] + 560*c[8],
		630*c[3] - 1260*c[4] + 1050*c[5] - 735*c[7],
		504*c[4] - 1260*c[5] + 1260*c[6] - 1176*c[8],
		420*c[5] - 1260*c[6] + 1470*c[7],
		360*c[6] - 1260*c[7] + 1680*c[8],
		315*c[7] - 1260*c[8],
		280 * c[8],
	}
	for d >= 0 && a[d] == 0 {
		d--
	}
	if d < 0 {
		return
	}
	// Reserve headroom for addition by bounding each Horner product by 2^62.
	limit := int64(1) << (62 - w.width)
	h := a[d]
	for d > 0 && -limit <= h && h <= limit {
		d--
		h = h*w.x + a[d]
	}
	if d == 0 && -limit <= h && h <= limit {
		total.Add(total, w.value.SetInt64(h*w.x))
		return
	}
	w.arg.SetInt64(w.x)
	w.value.SetInt64(h)
	for d > 0 {
		d--
		w.product.Mul(&w.value, &w.arg)
		w.value.Add(&w.product, w.term.SetInt64(a[d]))
	}
	total.Add(total, w.product.Mul(&w.value, &w.arg))
}

func fastCI(p *problem, tree *node) *big.Int {
	if p.length == 0 {
		return new(big.Int)
	}
	var w fastCIWork
	var prev [9]int64
	if !fastCIExpand(tree, &w, &prev) {
		return p.sum(tree)
	}
	if p.length == 1 {
		return big.NewInt(prev[0])
	}
	slices.Sort(p.cuts)
	total := new(big.Int)
	var simple int64
	scalar := tree.deg == 0 && p.length <= (1<<63-1)/1_000_000_000
	for _, x := range p.cuts {
		if x == w.x {
			continue
		}
		width := x - w.x
		w.x, w.width = x, bits.Len64(uint64(x))
		var next [9]int64
		if x < p.length && !fastCIExpand(tree, &w, &next) {
			return p.sum(tree)
		}
		if scalar {
			simple += width * prev[0]
		} else {
			// Sum prefix differences at cuts, with zero beyond the final cut.
			for i := 0; i <= tree.deg; i++ {
				prev[i] -= next[i]
			}
			fastCIPrefix(&w, total, &prev, tree.deg)
		}
		prev = next
	}
	if scalar {
		return total.SetInt64(simple)
	}
	return total.Quo(total, big.NewInt(2520))
}
