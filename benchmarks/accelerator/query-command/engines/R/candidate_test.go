package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func testInt(x int64) *Expr              { return &Expr{Op: "int", Value: x} }
func testField(i, f int) *Expr           { return &Expr{Op: "col", Table: i, Field: f} }
func testOp(op string, x, y *Expr) *Expr { return &Expr{Op: op, L: x, R: y} }

func testPower(e *Expr, k int) *Expr {
	if k == 1 {
		return e
	}
	return testOp("*", testPower(e, k/2), testPower(e, k-k/2))
}

// Evaluate the unexpanded tree on one complete selection.
func literalValue(e *Expr, chosen []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(chosen[e.Table][e.Field])
	}
	a, b := literalValue(e.L, chosen), literalValue(e.R, chosen)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	default:
		return a.Mul(a, b)
	}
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
	default:
		return op == "*"
	}
}

func literalSum(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	answer := new(big.Int)
	chosen := make([]Row, len(tables))
	var walk func(int)
	walk = func(i int) {
		if i < len(tables) {
			for _, r := range tables[i] {
				chosen[i] = r
				walk(i + 1)
			}
			return
		}
		for j, e := range edges {
			if !literalMatch(chosen[e.Parent][e.Left], e.Op, chosen[j+1][e.Right]) {
				return
			}
		}
		answer.Add(answer, literalValue(expr, chosen))
	}
	walk(0)
	return answer
}

func checkLiteral(t *testing.T, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := literalSum(tables, edges, expr)
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("tables %v, edges %v, got %v, want %v", tables, edges, got, want)
	}
}

func randomFormula(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 || r.Intn(5) == 0 {
		if r.Intn(3) == 0 {
			return testInt(int64(r.Intn(11) - 5))
		}
		return testField(r.Intn(n), r.Intn(4))
	}
	ops := [...]string{"+", "-", "*", "*"}
	return testOp(ops[r.Intn(len(ops))], randomFormula(r, n, depth-1), randomFormula(r, n, depth-1))
}

func TestSmallSignedTrees(t *testing.T) {
	r := rand.New(rand.NewSource(763812))
	ops := [...]string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 480; trial++ {
		size := 1 + r.Intn(8)
		tables := make([][]Row, size)
		edges := make([]Edge, size-1)
		room := 80
		for i := range tables {
			capRows := 4
			if room < capRows {
				capRows = room
			}
			nr := 1 + r.Intn(capRows)
			room /= nr
			rows := make([]Row, nr)
			for j := range rows {
				for k := range rows[j] {
					rows[j][k] = int64(r.Intn(9) - 4)
				}
			}
			if i > 0 {
				e := Edge{Parent: r.Intn(i), Left: r.Intn(4), Op: ops[r.Intn(len(ops))], Right: r.Intn(4)}
				edges[i-1] = e
				if trial%3 == 0 && e.Op != "*" {
					// Keep a witness through the tree in a third of the jobs.
					key := tables[e.Parent][0][e.Left]
					if e.Op == "<" || e.Op == "!=" {
						key++
					}
					if e.Op == ">" {
						key--
					}
					rows[0][e.Right] = key
				}
			}
			if trial%5 == 1 {
				rows[nr-1] = rows[0]
			}
			tables[i] = rows
		}
		if trial%23 == 0 {
			tables[r.Intn(size)] = nil
		}
		expr := randomFormula(r, size, 3)
		v := testField(r.Intn(size), r.Intn(4))
		switch trial % 4 {
		case 0:
			expr = testOp("+", testPower(v, 2), testOp("-", expr, expr))
		case 1:
			expr = testOp("*", testOp("-", v, testInt(2)), expr)
		case 2:
			expr = testOp("+", testInt(-7), expr)
		}
		checkLiteral(t, tables, edges, expr)
	}
}

func TestComparisonTiesAndCommonParent(t *testing.T) {
	rows := []Row{{3, 1, -3, 1}, {-2, 2, -2, 4}, {0, -4, 1, 2}, {0, -4, 1, 2}}
	other := []Row{{1, -1000000, 3, 2}, {0, 0, 4, -1}, {0, 0, -2, 6}, {1, 3, 2, -3}, {2, 1000000, 2, 7}}
	child := []Row{{-2, -7, 0, 0}, {0, 1, 2, 3}, {3, 7, 2, -5}}
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		edges := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 0, Left: 0, Op: op, Right: 1}, {Parent: 1, Left: 1, Op: "*", Right: 2}}
		tables := [][]Row{rows, child, other, rows}
		x, y := testField(2, 2), testField(2, 3)
		expr := testOp("*", testOp("-", x, y), testOp("+", x, y))
		checkLiteral(t, tables, edges, testInt(1))
		checkLiteral(t, tables, edges, expr)
		checkLiteral(t, tables, edges, testOp("+", testField(0, 1), testOp("*", x, testField(3, 3))))
	}
	chain := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 1, Left: 0, Op: "==", Right: 1}}
	tied := testOp("-", testField(0, 0), testField(2, 1))
	checkLiteral(t, [][]Row{rows, child, other}, chain, testOp("+", tied, testInt(17)))
	checkLiteral(t, [][]Row{rows, nil, other}, chain, testInt(-3))
	checkLiteral(t, [][]Row{rows, {{4, 0, 0, 0}}}, chain[:1], testInt(1))
}

func TestWideIntermediateAndSignedComplements(t *testing.T) {
	root := []Row{{0, 2, 0, 0}, {1, -3, 0, 0}}
	rows := make([]Row, 0, 24)
	for _, k := range []int64{0, 1, 2} {
		v := int64(1000000)
		if k == 1 {
			v = -v
		}
		for j := 0; j < 8; j++ {
			rows = append(rows, Row{k, v, v, 7})
		}
	}
	// Individual groups fit. The complement of the negative group needs 16*10^18.
	cube := testPower(testField(1, 1), 3)
	for _, op := range []string{"!=", "==", "<=", ">", "*"} {
		edge := []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}
		checkLiteral(t, [][]Row{root, rows}, edge, testOp("*", cube, testField(0, 1)))
		checkLiteral(t, [][]Row{root, rows[:16]}, edge, cube)
		// A zero total over the child rows can hide nonzero complements.
		checkLiteral(t, [][]Row{root, rows[:16]}, edge, testOp("*", cube, testField(0, 1)))
	}
	// Different projections cancel only after each has exceeded machine range.
	huge := testOp("-", testPower(testField(0, 1), 4), testPower(testField(0, 2), 4))
	checkLiteral(t, [][]Row{rows}, nil, testOp("+", huge, testInt(1)))
	checkLiteral(t, [][]Row{rows[:1]}, nil, testPower(testField(0, 2), 48))
	checkLiteral(t, [][]Row{rows[:1]}, nil, testPower(testInt(-1000000), 47))
	minProduct := testOp("*", testPower(testField(0, 0), 4), testField(0, 1))
	checkLiteral(t, [][]Row{{{32768, -8, 0, 0}}}, nil, testOp("*", minProduct, testInt(-1)))
}

func TestAllTermSlotsAndChangingSubtrees(t *testing.T) {
	tables := make([][]Row, 8)
	edges := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 0, Left: 0, Op: "<=", Right: 1}, {Parent: 1, Left: 1, Op: ">", Right: 0}, {Parent: 1, Left: 0, Op: "*", Right: 1},
		{Parent: 4, Left: 0, Op: "!=", Right: 1}, {Parent: 2, Left: 0, Op: "<", Right: 1}, {Parent: 5, Left: 1, Op: ">=", Right: 0}}
	expr := testInt(1)
	for i := range tables {
		tables[i] = []Row{{0, 1, -2, int64(i + 1)}, {0, 2, 3, -1}}
		if i < 6 {
			expr = testOp("*", expr, testOp("+", testField(i, 2), testField(i, 3)))
		}
	}
	checkLiteral(t, tables, edges, expr)
}

func TestExactLargeIndependentAndJoined(t *testing.T) {
	const n = 1024
	rows := make([]Row, n)
	for i := range rows {
		rows[i] = Row{1000000, -1000000, 1, 1}
	}
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	expr := testField(0, 1)
	want := big.NewInt(-1)
	factor := big.NewInt(n * 1000000)
	for i := range tables {
		tables[i] = rows
		want.Mul(want, factor)
		if i != 0 {
			expr = testOp("*", expr, testField(i, 0))
			edges[i-1] = Edge{Parent: (i - 1) / 2, Left: 2, Op: "*", Right: 3}
		}
	}
	for _, op := range []string{"*", "=="} {
		for j := range edges {
			edges[j].Op = op
		}
		got := Solve(tables, edges, expr)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("%s got %v, want %v", op, got, want)
		}
		got.SetInt64(71)
		again := Solve(tables, edges, expr)
		if again == nil || again.Cmp(want) != 0 || got.Int64() != 71 {
			t.Fatal("the result or an input was retained across calls")
		}
	}
}

func TestCellBoundaries(t *testing.T) {
	values := []int64{-1 << 63, -1<<63 + 1, -1, 0, 1, 1<<63 - 2, 1<<63 - 1}
	var x, y cell
	var tmp big.Int
	for _, a := range values {
		for _, b := range values {
			aa, bb := big.NewInt(a), big.NewInt(b)
			y.reset(b)
			x.reset(a)
			x.add(&y, &tmp)
			if x.read(&tmp).Cmp(new(big.Int).Add(aa, bb)) != 0 {
				t.Fatal("addition", a, b)
			}
			x.reset(a)
			x.multiply(&y, &tmp)
			if x.read(&tmp).Cmp(new(big.Int).Mul(aa, bb)) != 0 {
				t.Fatal("multiplication", a, b)
			}
			x.reset(a)
			x.complement(&y, &tmp)
			if x.read(&tmp).Cmp(new(big.Int).Sub(bb, aa)) != 0 {
				t.Fatal("complement", a, b)
			}
		}
	}
}
