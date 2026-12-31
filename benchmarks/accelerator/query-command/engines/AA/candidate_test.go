package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func testNumberExact(n int64) *Expr {
	return &Expr{Op: "int", Value: n}
}

func testFieldExact(table, field int) *Expr {
	return &Expr{Op: "col", Table: table, Field: field}
}

func testBinaryExact(op string, l, r *Expr) *Expr {
	return &Expr{Op: op, L: l, R: r}
}

func literalAmount(e *Expr, chosen []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(chosen[e.Table][e.Field])
	}
	l, r := literalAmount(e.L, chosen), literalAmount(e.R, chosen)
	switch e.Op {
	case "+":
		return l.Add(l, r)
	case "-":
		return l.Sub(l, r)
	case "*":
		return l.Mul(l, r)
	}
	panic("invalid expression in test")
}

func literalMatch(x int64, op string, y int64) bool {
	switch op {
	case "==":
		return x == y
	case "!=":
		return x != y
	case "<":
		return x < y
	case "<=":
		return x <= y
	case ">":
		return x > y
	case ">=":
		return x >= y
	case "*":
		return true
	}
	panic("invalid comparison in test")
}

func bruteAmount(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	chosen := make([]Row, len(tables))
	result := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			result.Add(result, literalAmount(expr, chosen))
			return
		}
		for _, row := range tables[i] {
			if i > 0 {
				edge := edges[i-1]
				if !literalMatch(chosen[edge.Parent][edge.Left], edge.Op, row[edge.Right]) {
					continue
				}
			}
			chosen[i] = row
			visit(i + 1)
		}
	}
	visit(0)
	return result
}

func compareExact(t *testing.T, tables [][]Row, edges []Edge, expr *Expr, want *big.Int) {
	t.Helper()
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("got %v, want %v with edges %v", got, want, edges)
	}
}

func randomAmount(r *rand.Rand, tables, depth int) *Expr {
	if depth == 0 || r.Intn(5) == 0 {
		if r.Intn(4) == 0 {
			return testNumberExact(int64(r.Intn(21) - 10))
		}
		return testFieldExact(r.Intn(tables), r.Intn(4))
	}
	op := [4]string{"+", "-", "*", "*"}[r.Intn(4)]
	return testBinaryExact(op, randomAmount(r, tables, depth-1), randomAmount(r, tables, depth-1))
}

func TestExactRandomTrees(t *testing.T) {
	rng := rand.New(rand.NewSource(193835))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 700; trial++ {
		count := 1 + rng.Intn(8)
		tables := make([][]Row, count)
		edges := make([]Edge, count-1)
		budget := 256
		for i := range tables {
			limit := budget
			if limit > 4 {
				limit = 4
			}
			size := 1 + rng.Intn(limit)
			budget /= size
			rows := make([]Row, size)
			for j := range rows {
				for k := range rows[j] {
					rows[j][k] = int64(rng.Intn(9) - 4)
				}
				if j > 0 && rng.Intn(4) == 0 {
					rows[j] = rows[0]
				}
			}
			tables[i] = rows
			if i > 0 {
				p, a, b := rng.Intn(i), rng.Intn(4), rng.Intn(4)
				op := ops[rng.Intn(len(ops))]
				if trial%7 == 0 {
					op = "*"
				} else if trial%2 == 1 {
					// Keep at least one complete tuple on odd trials.
					x, y := tables[p][0][a], rows[0][b]
					if !literalMatch(x, op, y) {
						if x < y {
							op = "<"
						} else if x > y {
							op = ">"
						} else {
							op = "=="
						}
					}
				}
				edges[i-1] = Edge{Parent: p, Left: a, Op: op, Right: b}
			}
		}
		if trial%26 == 0 {
			tables[rng.Intn(count)] = nil
		}
		expr := randomAmount(rng, count, 3)
		switch trial % 9 {
		case 0:
			expr = testNumberExact(-5)
		case 1:
			col := testFieldExact(rng.Intn(count), rng.Intn(4))
			expr = testBinaryExact("*", col, col)
		case 2:
			expr = testBinaryExact("-", expr, expr)
		case 3:
			expr = testBinaryExact("+", expr, expr)
		case 4:
			expr = testBinaryExact("*", expr, testFieldExact(0, 1))
		}
		compareExact(t, tables, edges, expr, bruteAmount(tables, edges, expr))
	}
}

func TestExactEndpointBuckets(t *testing.T) {
	left := []Row{{0, -1000000, 4, 1}, {0, -1, 7, 2}, {0, 0, -3, 5}, {0, 1, 5, -4}, {0, 1000000, -3, 0}}
	right := []Row{{1000000, 4, 0, 1}, {0, -7, 1, 4}, {-1000000, 8, 1, 3}, {0, -7, 1, 4}}
	expr := testBinaryExact("*",
		testBinaryExact("+", testFieldExact(0, 2), testFieldExact(1, 1)),
		testBinaryExact("-", testFieldExact(1, 3), testFieldExact(0, 3)))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		for _, tables := range [][][]Row{
			{left, right}, {left, right[:1]}, {left[:1], right},
			{left[1:4], right[1:2]}, {left[:1], right[:1]}, {left, nil},
		} {
			edges := []Edge{{Parent: 0, Left: 1, Op: op, Right: 0}}
			compareExact(t, tables, edges, expr, bruteAmount(tables, edges, expr))
			compareExact(t, tables, edges, testNumberExact(1), bruteAmount(tables, edges, testNumberExact(1)))
		}
	}
}

func TestExactAllProjections(t *testing.T) {
	// Twelve different fields in six binomials give 64 distinct products.
	tables := [][]Row{
		{{1, 2, -4, 3}, {-2, 5, 3, 4}, {0, 2, -4, 3}},
		{{-3, 4, 2, 1}, {0, 1, 2, 3}, {2, -1, 3, 7}},
		{{0, -7, 3, 1}, {2, 1, 2, -5}, {2, 1, 2, -5}},
	}
	edges := []Edge{{Parent: 0, Left: 0, Op: ">", Right: 0}, {Parent: 1, Left: 0, Op: "!=", Right: 0}}
	var expr *Expr
	for i := 0; i < 6; i++ {
		a, b := testFieldExact(i/4, i%4), testFieldExact((i+6)/4, (i+6)%4)
		factor := testBinaryExact("+", a, b)
		if expr == nil {
			expr = factor
		} else {
			expr = testBinaryExact("*", expr, factor)
		}
	}
	compareExact(t, tables, edges, expr, bruteAmount(tables, edges, expr))
}

func fieldPowerExact(table, field, n int) *Expr {
	if n == 1 {
		return testFieldExact(table, field)
	}
	return testBinaryExact("*", fieldPowerExact(table, field, n/2), fieldPowerExact(table, field, n-n/2))
}

func TestExactLargeIntermediates(t *testing.T) {
	// Build -2^63 without an out-of-range input literal.
	minimum := testNumberExact(-512)
	for i := 0; i < 3; i++ {
		minimum = testBinaryExact("*", minimum, testNumberExact(262144))
	}
	tables := [][]Row{{{1, 0, 0, 0}, {-1, 0, 0, 0}, {1, 0, 0, 0}}}
	for _, expr := range []*Expr{
		minimum,
		testBinaryExact("*", minimum, testNumberExact(-1)),
		testBinaryExact("*", testNumberExact(-1), minimum),
		testBinaryExact("-", minimum, testNumberExact(1)),
		testBinaryExact("*", minimum, testFieldExact(0, 0)),
	} {
		compareExact(t, tables, nil, expr, bruteAmount(tables, nil, expr))
	}

	wide := [][]Row{{{1000000, 0, 0, 0}, {-1000000, 0, 0, 0}, {1, 0, 0, 0}}}
	compareExact(t, wide, nil, fieldPowerExact(0, 0, 47), big.NewInt(1))
	// 48 leaves reach the full 95-node bound.
	expr := fieldPowerExact(0, 0, 48)
	want := bruteAmount(wide, nil, expr)
	compareExact(t, wide, nil, expr, want)
	returned := Solve(wide, nil, expr)
	returned.SetInt64(42)
	compareExact(t, wide, nil, expr, want)

	// Force promoted bucket sums, subtraction and cancellation.
	joined := [][]Row{
		{{-1, 3, 0, 0}, {0, -5, 0, 0}, {1, 7, 0, 0}},
		{{-1, 1000000, 0, 0}, {-1, 1000000, 0, 0}, {0, -1000000, 0, 0}, {1, 1, 0, 0}},
	}
	expr = testBinaryExact("*", testFieldExact(0, 1), fieldPowerExact(1, 1, 5))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">="} {
		edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}
		compareExact(t, joined, edges, expr, bruteAmount(joined, edges, expr))
	}
}

func TestExactAnalyticProducts(t *testing.T) {
	// Eight independent selections from 2^14 rows give 2^112 choices.
	rows := make([]Row, 1<<14)
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = rows
		if i != 0 {
			edges[i-1] = Edge{Parent: i / 2, Op: "*"}
		}
	}
	compareExact(t, tables, edges, testNumberExact(-7), new(big.Int).Lsh(big.NewInt(-7), 112))

	// Each key has 128 rows in every table. The two scores are 6 and
	// 30 before scaling, and each has 128^8 physical selections.
	pairs := make([]Row, 256)
	for i := 0; i < len(pairs); i += 2 {
		pairs[i] = Row{0, -3, 0, 0}
		pairs[i+1] = Row{1, 5, 0, 0}
	}
	for i := range tables {
		tables[i] = pairs
		if i != 0 {
			edges[i-1] = Edge{Parent: i / 2, Op: "=="}
		}
	}
	expr := testBinaryExact("*", testNumberExact(1000000), testBinaryExact("+", testFieldExact(0, 1),
		testBinaryExact("*", testFieldExact(4, 1), testFieldExact(7, 1))))
	compareExact(t, tables, edges, expr, new(big.Int).Lsh(big.NewInt(36000000), 56))
}

func TestExactManyBuckets(t *testing.T) {
	// IDs exceed one byte. A descending input also exposes in-place sorts.
	right := make([]Row, 321)
	for i := range right {
		right[i] = Row{int64(160 - i), int64(i - 80), 4, -9}
	}
	saved := append([]Row(nil), right...)
	left := []Row{{-161, 0, 0, 0}, {-160, 0, 0, 0}, {0, 0, 0, 0}, {160, 0, 0, 0}, {161, 0, 0, 0}}
	tables := [][]Row{left, right}
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">="} {
		edges := []Edge{{Op: op}}
		expr := testFieldExact(1, 1)
		compareExact(t, tables, edges, expr, bruteAmount(tables, edges, expr))
		for i := range saved {
			if right[i] != saved[i] {
				t.Fatalf("input row %d changed", i)
			}
		}
	}
}
