package engine

import (
	"math/big"
	"testing"
)

func ffInt(n int64) *Expr               { return &Expr{Op: "int", Value: n} }
func ffVar(i int) *Expr                 { return &Expr{Op: "var", Index: i} }
func ffBin(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

func literalCost(e *Expr, x []int64) *big.Int {
	switch e.Op {
	case "var":
		return big.NewInt(x[e.Index])
	case "int":
		return big.NewInt(e.Value)
	}
	l := literalCost(e.L, x)
	r := literalCost(e.R, x)
	switch e.Op {
	case "+":
		return l.Add(l, r)
	case "-":
		return l.Sub(l, r)
	default:
		return l.Mul(l, r)
	}
}

// Only used on the short fixtures, whose stops never exceed 34.
func literalTotal(bounds [][]int64, expr *Expr) *big.Int {
	x := make([]int64, len(bounds))
	total := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(bounds) {
			total.Add(total, literalCost(expr, x))
			return
		}
		row := bounds[i]
		stop := row[0]
		for j, multiplier := range row[1:] {
			stop += multiplier * x[j]
		}
		for k := int64(0); k < stop; k++ {
			x[i] = k
			visit(i + 1)
		}
	}
	visit(0)
	return total
}

func requireTotal(t *testing.T, bounds [][]int64, e *Expr, want *big.Int) {
	t.Helper()
	got := Solve(bounds, e)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("bounds %v gave %v, want %v", bounds, got, want)
	}
}

func smallBounds(d, id int) [][]int64 {
	rows := make([][]int64, d)
	variant := id / 6
	for i := range rows {
		row := make([]int64, i+1)
		row[0] = 2
		switch id % 6 {
		case 1:
			if i > 0 {
				row[i] = 1
			}
		case 2:
			if i == 0 {
				row[0] = 3
			} else {
				row[0], row[1] = int64((variant+i)%3), 1
			}
		case 3:
			row[0] = int64((variant + i) % 4)
		case 4:
			if i > 0 {
				row[0] = int64((variant + i) % 3)
				row[1+variant%i] = 1
			}
		case 5:
			if i == d-1 {
				row[0] = int64(variant % 3)
				for j := 1; j <= i; j++ {
					row[j] = int64((variant + 5*j) % 9)
				}
			}
		}
		rows[i] = row
	}
	return rows
}

func smallCost(d, id int) *Expr {
	if id == 0 {
		return ffInt(-17)
	}
	degree := 1 + (id/6+id%6)%(10-d)
	e := ffInt(int64(id%7 - 3))
	for j := 0; j < degree; j++ {
		v := ffVar((id + j) % d)
		w := ffVar((id + 2*j + 1) % d)
		var factor *Expr
		switch (id + j) % 4 {
		case 0:
			factor = ffBin("-", ffInt(1000000), v)
		case 1:
			factor = ffBin("+", ffBin("*", ffInt(-999999), v), w)
		case 2:
			factor = ffBin("-", v, ffInt(int64(j-3)))
		default:
			factor = ffBin("+", v, ffBin("-", w, ffInt(5)))
		}
		e = ffBin("*", e, factor)
	}
	return ffBin("-", e, ffBin("+", ffVar(id%d), ffInt(4)))
}

func TestSmallTotals(t *testing.T) {
	for d := 1; d <= 5; d++ {
		for id := 0; id < 72; id++ {
			rows, e := smallBounds(d, id), smallCost(d, id)
			requireTotal(t, rows, e, literalTotal(rows, e))
		}
	}
	for axis := 0; axis < 2; axis++ {
		p := ffVar(axis)
		for degree := 2; degree <= 8; degree++ {
			p = ffBin("*", p, ffVar(axis))
		}
		for offset := int64(0); offset <= 3; offset++ {
			rows := [][]int64{{8}, {offset, 3}}
			requireTotal(t, rows, p, literalTotal(rows, p))
		}
	}
	// Reach depth 24 with a coefficient much larger than a machine word.
	chain := ffInt(-1000000)
	for i := 1; i < 24; i++ {
		chain = ffBin("*", chain, ffInt(1000000))
	}
	two := [][]int64{{2}}
	requireTotal(t, two, chain, literalTotal(two, chain))
}

func fallingEight(axis int) *Expr {
	p := ffVar(axis)
	for j := int64(1); j < 8; j++ {
		p = ffBin("*", p, ffBin("-", ffVar(axis), ffInt(j)))
	}
	return p
}

func TestLargeTotals(t *testing.T) {
	const n int64 = 1_000_000_000_000_000

	// A strictly decreasing five-tuple chooses five different positions.
	strict := [][]int64{{n}, {0, 1}, {0, 0, 1}, {0, 0, 0, 1}, {0, 0, 0, 0, 1}}
	want := new(big.Int).Binomial(n, 5)
	want.Mul(want, big.NewInt(-17))
	requireTotal(t, strict, ffInt(-17), want)

	// Weighting a weak chain by its minimum counts a sixth, strictly
	// smaller index. Decrement the first five to get a weak six-tuple.
	weak := [][]int64{{n}, {1, 1}, {1, 0, 1}, {1, 0, 0, 1}, {1, 0, 0, 0, 1}}
	requireTotal(t, weak, ffVar(4), new(big.Int).Binomial(n+4, 6))

	// For outer x the inner loop repeats its cost x+2 times.
	// (x+2)(x)_8 = (x)_9 + 10(x)_8. Sum by counting subsets.
	pair := [][]int64{{n}, {2, 1}}
	u := new(big.Int).Binomial(n, 10)
	u.Mul(u, big.NewInt(362880))
	v := new(big.Int).Binomial(n, 9)
	v.Mul(v, big.NewInt(403200))
	requireTotal(t, pair, fallingEight(0), new(big.Int).Add(u, v))

	// Summing the inner falling factorial counts 8! times C(x+2,9).
	want = new(big.Int).Binomial(n+2, 10)
	want.Mul(want, big.NewInt(40320))
	requireTotal(t, pair, fallingEight(1), want)

	// A rectangle factors into five independent signed sums.
	box := make([][]int64, 5)
	product := ffInt(1)
	for i := range box {
		box[i] = make([]int64, i+1)
		box[i][0] = n
		product = ffBin("*", product, ffBin("-", ffVar(i), ffInt(1000000)))
	}
	one := new(big.Int).Binomial(n, 2)
	one.Sub(one, new(big.Int).Mul(big.NewInt(n), big.NewInt(1000000)))
	requireTotal(t, box, product, new(big.Int).Exp(one, big.NewInt(5), nil))

	// The last stop averages n + 8(n-1) over the n by n grid.
	grid := [][]int64{{n}, {n, 0}, {n, 8, 8}}
	want = new(big.Int).Mul(big.NewInt(n), big.NewInt(n))
	want.Mul(want, big.NewInt(9*n-8))
	requireTotal(t, grid, ffInt(1), want)
	requireTotal(t, [][]int64{{n}, {1, 0}, {0, 0, 8}}, ffInt(1), new(big.Int))
	requireTotal(t, [][]int64{{n}, {2, 0}, {0, 0, 8}}, ffInt(1), big.NewInt(8*n))
}

func TestIndependentResults(t *testing.T) {
	rows := [][]int64{{9}, {1, 2}}
	shared := ffBin("-", ffVar(0), ffVar(1))
	cost := ffBin("*", shared, shared)
	want := literalTotal(rows, cost)
	first := Solve(rows, cost)
	second := Solve(rows, cost)
	if first == nil || second == nil || first == second || first.Cmp(want) != 0 {
		t.Fatal("expected two fresh results")
	}
	first.SetInt64(-1)
	if second.Cmp(want) != 0 || rows[1][1] != 2 || shared.Op != "-" || shared.R.Index != 1 {
		t.Fatal("result storage or input was modified")
	}
	requireTotal(t, rows, ffBin("-", shared, shared), new(big.Int))
}
