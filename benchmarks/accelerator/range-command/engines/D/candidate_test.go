package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func numD(n int64) *Expr              { return &Expr{Op: "int", Value: n} }
func varD(i int) *Expr                { return &Expr{Op: "var", Index: i} }
func opD(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

func powD(e *Expr, p int) *Expr {
	if p == 0 {
		return numD(1)
	}
	out := e
	for k := 1; k < p; k++ {
		out = opD("*", out, e)
	}
	return out
}

func fallingD(i, count int) *Expr {
	out := varD(i)
	for j := 1; j < count; j++ {
		out = opD("*", out, opD("-", varD(i), numD(int64(j))))
	}
	return out
}

// Independent row-by-row reference. This is used only for small stops.
func evalD(e *Expr, x []int64) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "var":
		return big.NewInt(x[e.Index])
	}
	a, b := evalD(e.L, x), evalD(e.R, x)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	case "*":
		return a.Mul(a, b)
	}
	panic("unexpected expression")
}

func literalD(bounds [][]int64, e *Expr) *big.Int {
	result := new(big.Int)
	x := make([]int64, len(bounds))
	var visit func(int)
	visit = func(i int) {
		if i == len(bounds) {
			result.Add(result, evalD(e, x))
			return
		}
		row := bounds[i]
		stop := row[0]
		for j, weight := range row[1:] {
			stop += weight * x[j]
		}
		for v := int64(0); v < stop; v++ {
			x[i] = v
			visit(i + 1)
		}
	}
	visit(0)
	return result
}

func requireD(t *testing.T, b [][]int64, e *Expr, want *big.Int) {
	t.Helper()
	got := Solve(b, e)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("bounds %v got %v want %v", b, got, want)
	}
}

// Each multiplication splits the available degree. Four binary levels
// give at most 31 nodes, with both narrow and wide signed products.
func randomExprD(r *rand.Rand, d, degree, depth int) *Expr {
	if depth == 0 || r.Intn(4) == 0 {
		if degree > 0 && r.Intn(3) != 0 {
			return varD(r.Intn(d))
		}
		if r.Intn(5) == 0 {
			return numD(-1000000)
		}
		return numD(int64(r.Intn(17) - 8))
	}
	op := [...]string{"+", "-", "*", "*"}[r.Intn(4)]
	left, right := degree, degree
	if op == "*" {
		left = r.Intn(degree + 1)
		right = degree - left
	}
	return opD(op, randomExprD(r, d, left, depth-1), randomExprD(r, d, right, depth-1))
}

func TestSmallRangesD(t *testing.T) {
	random := rand.New(rand.NewSource(661204))
	for trial := 0; trial < 320; trial++ {
		d, mode := 1+trial%5, trial/5%8
		bounds := make([][]int64, d)
		for i := range bounds {
			row := make([]int64, i+1)
			row[0] = 1 + int64(random.Intn(3))
			if i > 0 {
				switch mode {
				case 1: // nonincreasing indices
					row[0], row[i] = 1, 1
				case 2: // two parents, both with small constant stops
					if i >= 2 {
						row[0], row[1], row[2] = 1, 1, 1
					}
				case 3: // the second index is always zero when present
					bounds[0][0] = 2
					if i == 1 {
						row[0], row[1] = 0, 1
					} else {
						row[2] = 8
					}
				case 4:
					if i == d-1 {
						row[1] = int64(1 + random.Intn(8))
					}
				case 5: // empty inner loop
					if i == d-1 {
						row[0] = 0
					}
				case 6:
					row[0], row[i] = int64(random.Intn(2)), 1
				case 7: // alternating dependent and independent ranges
					if i%2 == 1 {
						row[0], row[i] = 0, 2
					}
				}
			}
			bounds[i] = row
		}
		e := randomExprD(random, d, 10-d, 4)
		requireD(t, bounds, e, literalD(bounds, e))
	}
}

func TestMomentDegreesD(t *testing.T) {
	// Eleven points determine even the highest degree scalar sum.
	for degree := 0; degree <= 9; degree++ {
		for n := int64(0); n <= 11; n++ {
			b := [][]int64{{n}}
			e := powD(varD(0), degree)
			requireD(t, b, e, literalD(b, e))
		}
		if degree <= 8 {
			b := [][]int64{{6}, {2, 3}}
			for i := 0; i < 2; i++ {
				e := powD(varD(i), degree)
				requireD(t, b, e, literalD(b, e))
			}
		}
	}
}

func TestStrictChainsD(t *testing.T) {
	for n := int64(0); n <= 12; n++ {
		b := [][]int64{{n}, {0, 1}, {0, 0, 1}, {0, 0, 0, 1}, {0, 0, 0, 0, 1}}
		for _, e := range []*Expr{numD(1), fallingD(4, 5)} {
			requireD(t, b, e, literalD(b, e))
		}
	}
}

func TestDenseAndSingletonD(t *testing.T) {
	// The fifth power expands to all 252 possible monomials here.
	sum := numD(-2)
	for i := 0; i < 5; i++ {
		sum = opD("+", sum, varD(i))
	}
	e := powD(sum, 5)
	b := [][]int64{{2}, {1, 1}, {2, 1, 1}, {1, 1, 1, 1}, {1, 1, 1, 1, 1}}
	requireD(t, b, e, literalD(b, e))

	// The middle index is always zero when present. It must still
	// suppress the outer prefix x=0, where its range is empty.
	b = [][]int64{{2}, {0, 1}, {3, 0, 8}}
	requireD(t, b, opD("+", numD(1), varD(1)), big.NewInt(3))
}

func TestFreshResultsD(t *testing.T) {
	bounds := [][]int64{{7}, {2, 1}, {1, 0, 1}}
	shared := opD("-", varD(2), numD(4))
	expr := opD("*", shared, shared)
	want := literalD(bounds, expr)
	a, b := Solve(bounds, expr), Solve(bounds, expr)
	if a == nil || b == nil || a == b || a.Cmp(want) != 0 || b.Cmp(want) != 0 {
		t.Fatal("invalid answer or shared result")
	}
	a.SetInt64(-1)
	if b.Cmp(want) != 0 || shared.L.Index != 2 || shared.R.Value != 4 {
		t.Fatal("result or expression storage changed")
	}
	for i, row := range [][]int64{{7}, {2, 1}, {1, 0, 1}} {
		if !slices.Equal(row, bounds[i]) {
			t.Fatal("input bound changed")
		}
	}
	requireD(t, bounds, expr, want)
	requireD(t, bounds, opD("-", shared, shared), big.NewInt(0))
}

func TestLargeExactSumsD(t *testing.T) {
	const n int64 = 1000000000000000

	// Choosing five decreasing indices and five still smaller distinct
	// ones in arbitrary order gives 5! times C(n,10).
	chain := [][]int64{{n}, {0, 1}, {0, 0, 1}, {0, 0, 0, 1}, {0, 0, 0, 0, 1}}
	requireD(t, chain, numD(1), new(big.Int).Binomial(n, 5))
	ten := new(big.Int).Binomial(n, 10)
	requireD(t, chain, fallingD(4, 5), ten.Mul(ten, big.NewInt(120)))

	// (x+1) times x falling eight is (x+1) falling nine.
	nine := new(big.Int).Binomial(n+1, 10)
	requireD(t, [][]int64{{n}, {1, 1}}, fallingD(0, 8), nine.Mul(nine, big.NewInt(362880)))

	// The five independent first moments factor, even with a coefficient
	// whose magnitude is already much larger than a machine word.
	block := make([][]int64, 5)
	expr := powD(numD(-1000000), 9)
	for i := range block {
		block[i] = make([]int64, i+1)
		block[i][0] = n
		expr = opD("*", expr, varD(i))
	}
	first := new(big.Int).Binomial(n, 2)
	want := new(big.Int).Exp(first, big.NewInt(5), nil)
	factor := new(big.Int).Exp(big.NewInt(-1000000), big.NewInt(9), nil)
	requireD(t, block, expr, want.Mul(want, factor))

	// The mean stop over the two independent axes is n + 8(n-1).
	plane := [][]int64{{n}, {n, 0}, {n, 8, 8}}
	area := new(big.Int).Mul(big.NewInt(n), big.NewInt(n))
	requireD(t, plane, numD(1), area.Mul(area, big.NewInt(9*n-8)))
	requireD(t, plane, opD("-", varD(0), varD(1)), big.NewInt(0))

	// Two independent triangles. Summing y below 8x gives 32x²-4x.
	// Summing the first z odd integers gives z².
	triangles := [][]int64{{n}, {0, 8}, {n, 0, 0}, {0, 0, 0, 1}, {1, 0, 0, 0, 0}}
	squares := new(big.Int).Binomial(n, 3)
	squares.Mul(squares, big.NewInt(2)).Add(squares, first)
	subtotal := new(big.Int).Mul(squares, big.NewInt(32))
	subtotal.Sub(subtotal, new(big.Int).Mul(first, big.NewInt(4)))
	odd := opD("+", opD("*", numD(2), varD(3)), numD(1))
	requireD(t, triangles, opD("*", varD(1), odd), subtotal.Mul(subtotal, squares))

	// Maximal offsets and coefficients. The sum of 2z+1-B below B
	// vanishes for every choice of the first four coordinates.
	maximal := [][]int64{{n}, {n, 8}, {n, 8, 8}, {n, 8, 8, 8}, {n, 8, 8, 8, 8}}
	stop := powD(numD(100000), 3)
	for i := 0; i < 4; i++ {
		stop = opD("+", stop, opD("*", numD(8), varD(i)))
	}
	centered := opD("-", opD("+", opD("*", numD(2), varD(4)), numD(1)), stop)
	requireD(t, maximal, centered, new(big.Int))
}
