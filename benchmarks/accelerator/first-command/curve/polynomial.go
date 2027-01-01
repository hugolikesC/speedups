// The selected method from the 24-way Curve arithmetic comparison.
package curve

import (
	"math/big"
	"math/bits"
	"slices"
)

type boundaryPoint struct {
	x         int64
	k         int
	arg, test big.Int
}

// Walk only active branches. The second result bounds the sum of absolute
// coefficients, so it bounds every partial convolution too. Degree -1 asks
// the caller to use arbitrary precision throughout for a large expression.
func coefficients(v *node, pt *boundaryPoint, a *[9]int64) (int, uint64) {
	for v.op == "if" {
		x, k := pt.x, pt.k
		var s int64
		switch {
		case x == 0:
			s = int64(v.c.Sign())
		case (v.a.Sign() == 0 || v.a.BitLen()+2*k <= 61) &&
			v.b.BitLen()+k <= 61 && v.c.BitLen() <= 61:
			// Each of the three terms has magnitude below 2^61.
			s = (v.a.Int64()*x+v.b.Int64())*x + v.c.Int64()
		default:
			y, z := pt.arg.SetInt64(x), &pt.test
			z.Mul(v.a, y).Add(z, v.b).Mul(z, y).Add(z, v.c)
			s = int64(z.Sign())
		}
		if s < 0 && (v.test == "<" || v.test == "<=" || v.test == "!=") ||
			s == 0 && (v.test == "==" || v.test == "<=" || v.test == ">=") ||
			s > 0 && (v.test == ">" || v.test == ">=" || v.test == "!=") {
			v = v.left
		} else {
			v = v.right
		}
	}
	switch v.op {
	case "int":
		a[0] = v.c.Int64()
		return 0, uint64(max(a[0], -a[0]))
	case "x":
		a[1] = 1
		return 1, 1
	}
	var b [9]int64
	d, left := coefficients(v.left, pt, a)
	e, right := coefficients(v.right, pt, &b)
	upper, mass := uint64(0), left+right
	if v.op == "*" {
		upper, mass = bits.Mul64(left, right)
	}
	if d < 0 || e < 0 || upper != 0 || mass > 1<<50 {
		return -1, 0
	}
	if v.op == "*" {
		// Descending order keeps unread coefficients intact.
		for i := d; i >= 0; i-- {
			t := a[i]
			a[i] = t * b[0]
			for j := 1; j <= e; j++ {
				a[i+j] += t * b[j]
			}
		}
		d += e
	} else {
		sign := int64(1)
		if v.op == "-" {
			sign = -1
		}
		for i := 0; i <= e; i++ {
			a[i] += sign * b[i]
		}
		d = max(d, e)
	}
	for d > 0 && a[d] == 0 {
		d--
	}
	return d, mass
}

// A cut contributes the prefix of the polynomial on its left minus the
// prefix on its right. This needs just one endpoint evaluation per change.
func integrate(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	slices.Sort(p.cuts)
	var pt boundaryPoint
	var prev [9]int64
	var small, last int64 // last=0 also skips the empty input
	var t, c big.Int
	for i := len(p.cuts) - 1; i >= 0; i-- {
		hi := p.cuts[i]
		if hi == last {
			continue
		}
		last = hi
		pt.x = hi - 1
		pt.k = bits.Len64(uint64(pt.x))
		var q [9]int64
		if deg, _ := coefficients(tree, &pt, &q); deg < 0 {
			return p.sum(tree)
		}
		d := -1
		for j := range tree.deg + 1 {
			q[j], prev[j] = q[j]-prev[j], q[j]
			if q[j] != 0 {
				d = j
			}
		}
		if d < 0 {
			continue
		}

		// Transform P into H(t)=sum q[j]*t^(j+1) with H(0)=0 and
		// H(t+1)-H(t)=2520*P(t). Each coefficient is bounded by the
		// largest multiplier (2520) times the mass of P (at most 2^51).
		q[0] = 2520*q[0] - 1260*q[1] + 420*q[2]
		q[1] = 1260 * (q[1] - q[2])
		q[2] *= 840
		if d > 2 {
			q[0] += -84*q[4] + 60*q[6] - 84*q[8]
			q[1] += 630*q[3] - 210*q[5] + 210*q[7]
			q[2] += -1260*q[3] + 840*q[4] - 420*q[6] + 560*q[8]
			q[3] = 630*q[3] - 1260*q[4] + 1050*q[5] - 735*q[7]
			q[4] = 504*q[4] - 1260*q[5] + 1260*q[6] - 1176*q[8]
			q[5] = 420*q[5] - 1260*q[6] + 1470*q[7]
			q[6] = 360*q[6] - 1260*q[7] + 1680*q[8]
			q[7] = 315*q[7] - 1260*q[8]
			q[8] *= 280
		}

		// Switch Horner arithmetic before a product exceeds 2^61.
		// Even after adding 2520*2^51 the result fits a signed word.
		limit := int64(1) << (61 - bits.Len64(uint64(hi)))
		v := q[d]
		for ; d >= 0 && v >= -limit && v <= limit; d-- {
			v *= hi
			if d > 0 {
				v += q[d-1]
			}
		}
		if d < 0 {
			// At most four cuts per conditional plus the length, fewer
			// than 2520 in all. Each complete prefix divides exactly.
			small += v / 2520
			continue
		}
		x := pt.arg.SetInt64(hi)
		t.SetInt64(v)
		for ; d >= 0; d-- {
			t.Mul(&t, x)
			if d > 0 && q[d-1] != 0 {
				t.Add(&t, c.SetInt64(q[d-1]))
			}
		}
		total.Add(total, &t)
	}
	if total.Sign() == 0 {
		return total.SetInt64(small)
	}
	total.Quo(total, big.NewInt(2520))
	return total.Add(total, c.SetInt64(small))
}
