package expert

import "math/big"

// x is the length and w is one plus the heading count.
// The sum of w*x*x is split into a small remainder and an exact subtotal.
type moments struct {
	n, x, xx   int64
	w, wx, wxx int64
	subtotal   big.Int
}

const (
	maxSigned  int64 = 1<<63 - 1
	largestRow int64 = 1000001 * 1000000 * 1000000
	headroom         = maxSigned - largestRow
)

func (m *moments) collect(rows []Row) {
	var lines, squares, weights, weightedLines, part int64
	var scratch big.Int
	for i := range rows {
		w, x := rows[i][2]+1, rows[i][3]
		wx := w * x
		lines += x
		squares += x * x
		weights += w
		weightedLines += wx
		part += wx * x
		// Leave room for the next row, regardless of its sign.
		if part > headroom || part < -headroom {
			m.subtotal.Add(&m.subtotal, scratch.SetInt64(part))
			part = 0
		}
	}
	m.n, m.x, m.xx = int64(len(rows)), lines, squares
	m.w, m.wx, m.wxx = weights, weightedLines, part
}

// None of the collected small sums can be the signed minimum.
// There are eight products when the two doubled terms are counted twice.
func smallProduct(a, b int64) bool {
	if a < 0 {
		a = -a
	}
	if b < 0 {
		b = -b
	}
	return b == 0 || a <= (maxSigned/8)/b
}

func (a *moments) fits(b *moments) bool {
	return a.subtotal.Sign() == 0 &&
		smallProduct(a.wxx, b.n) &&
		smallProduct(a.wx, b.x) &&
		smallProduct(a.w, b.xx)
}

func (a *moments) contribution(b *moments) int64 {
	return a.wxx*b.n - 2*(a.wx*b.x) + a.w*b.xx
}

func wideSum(left, right *moments) *big.Int {
	var total, term, factor big.Int
	addSide := func(a, b *moments) {
		term.SetInt64(a.wxx)
		term.Add(&term, &a.subtotal)
		term.Mul(&term, factor.SetInt64(b.n))
		total.Add(&total, &term)

		term.SetInt64(a.wx)
		term.Mul(&term, factor.SetInt64(b.x))
		term.Lsh(&term, 1)
		total.Sub(&total, &term)

		term.SetInt64(a.w)
		term.Mul(&term, factor.SetInt64(b.xx))
		total.Add(&total, &term)
	}
	addSide(left, right)
	addSide(right, left)
	return &total
}

// Solve sums squared length differences over ordered pairs, weighted by
// the number of review starting points in both documents.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	var a, b moments
	a.collect(left)
	b.collect(right)
	if a.fits(&b) && b.fits(&a) {
		return big.NewInt(a.contribution(&b) + b.contribution(&a))
	}
	return wideSum(&a, &b)
}
