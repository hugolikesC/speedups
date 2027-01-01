package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Bound the sum of absolute coefficients, including partial convolutions.
// Two adjacent polynomials can be subtracted and scaled by 64 in int64.
const fastASLimit uint64 = (1 << 56) - 1

// Select the active branches once at x, then accumulate ordinary powers.
// A returned bound above fastASLimit asks the caller for exact fallback.
func fastASPoly(v *node, x int64, width int, tmp *big.Int) (out [5]int64, bound uint64) {
	for v.op == "if" {
		var y int64
		if x == 0 {
			y = int64(v.c.Sign())
		} else if (v.a.Sign() == 0 || v.a.BitLen()+2*width <= 61) &&
			v.b.BitLen()+width <= 61 && v.c.BitLen() <= 61 {
			// Each term has magnitude below 2^61, including its powers of x.
			y = (v.a.Int64()*x+v.b.Int64())*x + v.c.Int64()
		} else {
			at := big.NewInt(x)
			tmp.Mul(v.a, at).Add(tmp, v.b).Mul(tmp, at).Add(tmp, v.c)
			y = int64(tmp.Sign())
		}
		var yes bool
		switch v.test {
		case "<":
			yes = y < 0
		case "<=":
			yes = y <= 0
		case "==":
			yes = y == 0
		case "!=":
			yes = y != 0
		case ">=":
			yes = y >= 0
		case ">":
			yes = y > 0
		}
		if yes {
			v = v.left
		} else {
			v = v.right
		}
	}
	switch v.op {
	case "int":
		out[0] = v.c.Int64()
		return out, uint64(max(out[0], -out[0]))
	case "x":
		out[1] = 1
		return out, 1
	}
	a, u := fastASPoly(v.left, x, width, tmp)
	if u > fastASLimit || (u == 0 && v.op == "*") {
		return out, u
	}
	b, w := fastASPoly(v.right, x, width, tmp)
	if w > fastASLimit {
		return out, w
	}
	if v.op == "*" {
		high, low := bits.Mul64(u, w)
		if high != 0 || low > fastASLimit {
			return out, fastASLimit + 1
		}
		for i := 0; i <= v.left.deg; i++ {
			if a[i] != 0 {
				for j := 0; j <= v.right.deg; j++ {
					out[i+j] += a[i] * b[j]
				}
			}
		}
		return out, low
	}
	if v.op == "+" {
		for i := 0; i <= v.deg; i++ {
			out[i] = a[i] + b[i]
		}
	} else {
		for i := 0; i <= v.deg; i++ {
			out[i] = a[i] - b[i]
		}
	}
	return out, u + w
}

func fastAS(p *problem, tree *node) *big.Int {
	if p.length == 0 {
		return new(big.Int)
	}
	if p.length == 1 {
		return new(big.Int).Set(tree.value(new(big.Int)))
	}
	if tree.deg > 4 {
		return p.sum(tree)
	}
	slices.Sort(p.cuts)
	var right [5]int64
	var rightBound uint64
	var small int64
	var total, term, arg, tmp big.Int
	// At each cut h, only the difference between the left and right
	// polynomials contributes to the telescoping sum of prefixes.
	// Beyond the final cut the right polynomial is zero.
	for i := len(p.cuts) - 1; i >= 0; i-- {
		h := p.cuts[i]
		if i > 0 && h == p.cuts[i-1] {
			continue
		}
		width := bits.Len64(uint64(h))
		left, bound := fastASPoly(tree, h-1, width, &tmp)
		if bound > fastASLimit {
			return p.sum(tree)
		}
		if left == right {
			continue
		}
		a, b := left[0]-right[0], left[1]-right[1]
		c, d, e := left[2]-right[2], left[3]-right[3], left[4]-right[4]
		// Power sums give 60 times the prefix over [0,h) as h*f(h).
		// Its increment is 60*(a + b*h + c*h^2 + d*h^3 + e*h^4).
		// Each original coefficient has absolute weights totaling at most 64.
		f := [5]int64{60*a - 30*b + 10*c - 2*e, 30*b - 30*c + 15*d,
			20*c - 30*d + 20*e, 15*d - 30*e, 12 * e}
		k := tree.deg
		for k > 0 && f[k] == 0 {
			k--
		}
		// At most 47 conditionals give 4*47+1 cuts. Each scaled prefix is
		// exactly divisible by 60, so 61 bits before division leave
		// room for all 189 small contributions even with equal signs.
		if bits.Len64(bound+rightBound)+6+(k+1)*width <= 61 {
			v := f[k]
			for k > 0 {
				k--
				v = v*h + f[k]
			}
			small += v * h / 60
		} else {
			arg.SetInt64(h)
			term.SetInt64(f[k])
			for k > 0 {
				k--
				term.Mul(&term, &arg)
				if f[k] != 0 {
					term.Add(&term, tmp.SetInt64(f[k]))
				}
			}
			total.Add(&total, term.Mul(&term, &arg))
		}
		right, rightBound = left, bound
	}
	if total.Sign() == 0 {
		return big.NewInt(small)
	}
	total.Quo(&total, big.NewInt(60))
	return total.Add(&total, tmp.SetInt64(small))
}
