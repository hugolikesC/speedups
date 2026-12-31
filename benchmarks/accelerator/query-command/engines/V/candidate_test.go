package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func testLiteral(x int64) *Expr          { return &Expr{Op: "int", Value: x} }
func testColumn(i, f int) *Expr          { return &Expr{Op: "col", Table: i, Field: f} }
func testOp(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

func tupleMatch(x int64, op string, y int64) bool {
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
	panic("unexpected filter")
}

func tupleValue(e *Expr, selected []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(selected[e.Table][e.Field])
	}
	x, y := tupleValue(e.L, selected), tupleValue(e.R, selected)
	switch e.Op {
	case "+":
		return x.Add(x, y)
	case "-":
		return x.Sub(x, y)
	case "*":
		return x.Mul(x, y)
	}
	panic("unexpected expression")
}

// Only used for tiny examples. Check the entire tuple before evaluating
// the original expression tree, with no grouping or distribution.
func enumerateTiny(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	answer := new(big.Int)
	selected := make([]Row, len(tables))
	var visit func(int)
	visit = func(i int) {
		if i < len(tables) {
			for _, row := range tables[i] {
				selected[i] = row
				visit(i + 1)
			}
			return
		}
		for j, edge := range edges {
			if !tupleMatch(selected[edge.Parent][edge.Left], edge.Op, selected[j+1][edge.Right]) {
				return
			}
		}
		answer.Add(answer, tupleValue(expr, selected))
	}
	visit(0)
	return answer
}

func verifyTiny(t *testing.T, id int, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := enumerateTiny(tables, edges, expr)
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("case %d got %v want %v with tables %v and edges %v", id, got, want, tables, edges)
	}
}

func testRandomExpr(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 {
		if r.Intn(4) == 0 {
			return testLiteral(int64(r.Intn(11) - 5))
		}
		return testColumn(r.Intn(n), r.Intn(4))
	}
	op := []string{"+", "-", "*"}[r.Intn(3)]
	return testOp(op, testRandomExpr(r, n, depth-1), testRandomExpr(r, n, depth-1))
}

func TestRandomTuples(t *testing.T) {
	r := rand.New(rand.NewSource(473129))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 512; trial++ {
		n := 1 + r.Intn(8)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		budget := 128
		for i := range tables {
			limit := budget
			if limit > 4 {
				limit = 4
			}
			rows := make([]Row, 1+r.Intn(limit))
			budget /= len(rows)
			for j := range rows {
				for f := range rows[j] {
					rows[j][f] = int64(r.Intn(7) - 3)
				}
			}
			if i > 0 {
				e := Edge{Parent: r.Intn(i), Left: r.Intn(4), Op: ops[r.Intn(len(ops))], Right: r.Intn(4)}
				edges[i-1] = e
				// On half the inputs guarantee at least one complete match
				// before optionally replacing a table with an empty table.
				if trial%2 == 0 {
					v := tables[e.Parent][0][e.Left]
					switch e.Op {
					case "<", "!=":
						v++
					case ">":
						v--
					}
					rows[0][e.Right] = v
				}
			}
			if len(rows) >= 2 && r.Intn(3) == 0 {
				rows[len(rows)-1] = rows[0]
			}
			tables[i] = rows
		}
		if trial%23 == 0 {
			tables[r.Intn(n)] = nil
		}
		expr := testRandomExpr(r, n, 3)
		switch trial % 7 {
		case 0:
			expr = testLiteral(-3)
		case 1:
			expr = testOp("*", expr, testOp("*", testColumn(n-1, 3), testColumn(n-1, 3)))
		case 2:
			a := testOp("*", testColumn(0, 2), testColumn(n-1, 1))
			b := testOp("*", testColumn(n-1, 1), testColumn(0, 2))
			expr = testOp("-", testOp("+", a, expr), b)
		}
		verifyTiny(t, trial, tables, edges, expr)
	}
}

func TestComparisonDirections(t *testing.T) {
	a := []Row{{-1000000, -5}, {0, 2}, {0, 2}, {4, 7}, {1000000, -11}}
	b := []Row{{-1000000, 8}, {-3, -7}, {0, -5}, {2, 1}, {2, 1}, {4, 3}, {1000000, 9}}
	for _, pair := range [][2][]Row{{a, b}, {b, a}, {a, a}, {a[:1], b[:1]}, {a[:1], b[1:]}, {b[1:], a[:1]}} {
		for j, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
			tables := [][]Row{pair[0], pair[1]}
			edges := []Edge{{Op: op}}
			verifyTiny(t, j, tables, edges, testLiteral(1))
			// Reuse a child's fourth power, alternate wide and narrow
			// contributions, then request the count for a constant.
			large := testOp("*", testPower(1, 0, 4), testColumn(0, 1))
			again := testOp("*", testPower(1, 0, 4), testColumn(0, 0))
			small := testOp("*", testColumn(1, 1), testColumn(0, 1))
			e := testOp("+", testOp("-", large, again), testOp("+", small, testLiteral(-2)))
			verifyTiny(t, j, tables, edges, e)
		}
	}
}

func testPower(table, field, n int) *Expr {
	if n == 1 {
		return testColumn(table, field)
	}
	return testOp("*", testPower(table, field, n/2), testPower(table, field, n-n/2))
}

func TestWidePowersAndCancellation(t *testing.T) {
	tables := [][]Row{{{-1000000, 1000000, 2, 1000000}}}
	full := testPower(0, 3, 48)
	verifyTiny(t, 0, tables, nil, full)
	difference := testOp("-", testPower(0, 0, 4), testPower(0, 1, 4))
	verifyTiny(t, 1, tables, nil, testOp("+", difference, testLiteral(7)))
	coefficient := testLiteral(-1000000)
	for i := 0; i < 9; i++ {
		coefficient = testOp("*", coefficient, testLiteral(1000000))
	}
	weighted := testOp("*", coefficient, testColumn(0, 2))
	verifyTiny(t, 2, tables, nil, weighted)
	verifyTiny(t, 3, tables, nil, testOp("-", testPower(0, 2, 8), testPower(0, 2, 8)))
	verifyTiny(t, 4, tables, nil, testOp("*", full.L, testLiteral(0)))
	verifyTiny(t, 5, [][]Row{{{-8}}}, nil, testPower(0, 0, 21))
	verifyTiny(t, 6, [][]Row{{{8}}}, nil, testPower(0, 0, 21))
}

func TestIncompatibleBranches(t *testing.T) {
	// Each edge alone permits a match. No parent satisfies both filters.
	tables := [][]Row{{{0}, {1}}, {{0}, {0}}, {{1}, {1}}}
	edges := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 0, Left: 0, Op: "==", Right: 0}}
	verifyTiny(t, 0, tables, edges, testLiteral(5))
	edges[1].Op = "!="
	verifyTiny(t, 1, tables, edges, testLiteral(5))
}

func TestChangingFactorBounds(t *testing.T) {
	tables := [][]Row{
		{{0, 131072}, {1, -65536}},
		{{0, 1, 1000000, -5}, {1, 2, 500000, 1000000}, {1, 2, 500000, 1000000}},
	}
	edges := []Edge{{Parent: 0, Left: 0, Op: "<=", Right: 0}}
	// The first two child summaries fit in int64. Only the first stays
	// narrow when multiplied by the cube of the parent field. Verify this
	// prefix separately so later oversized terms cannot hide an error.
	head := testOp("+", testColumn(1, 1), testColumn(1, 2))
	verifyTiny(t, 0, tables, edges, testOp("*", testPower(0, 1, 3), head))
	mix := testOp("-", head, testPower(1, 2, 4))
	mix = testOp("+", mix, testPower(1, 1, 2))
	mix = testOp("+", mix, testPower(1, 3, 4))
	expr := testOp("*", testPower(0, 1, 3), mix)
	want := enumerateTiny(tables, edges, expr)
	first := Solve(tables, edges, expr)
	second := Solve(tables, edges, expr)
	if first == nil || second == nil || first.Cmp(want) != 0 || second.Cmp(want) != 0 {
		t.Fatalf("successive calls got %v and %v want %v", first, second, want)
	}
	first.Add(first, big.NewInt(1))
	if second.Cmp(want) != 0 {
		t.Fatal("answers share mutable storage")
	}
}

func TestSixtyFourTerms(t *testing.T) {
	tables := [][]Row{
		{{2, -2, 3, 4}, {-1, 1, 1, 2}},
		{{2, 5, 3, -7}, {0, 1, -3, 2}, {-1, 0, 2, 3}},
		{{0, 5, -1, 1}, {0, 5, -1, 1}, {1, 4, 2, 3}},
		{{0, -3, 1, 2}, {0, 2, 1, 3}},
		{{3, 2, 7, 8}, {-3, 4, -3, 0}},
	}
	edges := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 0, Left: 0, Op: ">=", Right: 0}, {Parent: 1, Left: 1, Op: "!=", Right: 1}, {Parent: 2, Left: 1, Op: "*", Right: 1}}
	expr := testLiteral(1)
	for i := 0; i < 6; i++ {
		expr = testOp("*", expr, testOp("-", testColumn(i%5, i%4), testLiteral(int64(i+1))))
	}
	verifyTiny(t, 0, tables, edges, expr)
}

func TestHugeProduct(t *testing.T) {
	const size = 512
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	expr := testLiteral(-1)
	want := big.NewInt(-1)
	for i := range tables {
		tables[i] = make([]Row, size)
		for j := range tables[i] {
			sign := int64(1 - 2*(j%2))
			tables[i][j] = Row{sign * 1000000, sign * int64(i+1), int64(j % 2)}
		}
		if i > 0 {
			edges[i-1] = Edge{Parent: i - 1, Left: 2, Op: "*", Right: 2}
		}
		expr = testOp("*", expr, testOp("*", testColumn(i, 0), testColumn(i, 1)))
		want.Mul(want, big.NewInt(size*1000000*int64(i+1)))
	}
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("independent product got %v want %v", got, want)
	}
	// Under equality, all rows must have the same parity. Two choices
	// remain for parity, with half the rows in each table for either one.
	for i := range edges {
		edges[i].Op = "=="
	}
	count := new(big.Int).Exp(big.NewInt(size/2), big.NewInt(8), nil)
	count.Lsh(count, 1)
	got = Solve(tables, edges, testLiteral(1))
	if got == nil || got.Cmp(count) != 0 {
		t.Fatalf("filtered count got %v want %v", got, count)
	}
}
