package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func testNumber(v int64) *Expr { return &Expr{Op: "int", Value: v} }
func testColumn(table, field int) *Expr {
	return &Expr{Op: "col", Table: table, Field: field}
}
func testBinary(op string, left, right *Expr) *Expr {
	return &Expr{Op: op, L: left, R: right}
}

func oracleValue(e *Expr, selected []Row) *big.Int {
	if e.Op == "int" {
		return big.NewInt(e.Value)
	}
	if e.Op == "col" {
		return big.NewInt(selected[e.Table][e.Field])
	}
	a := oracleValue(e.L, selected)
	b := oracleValue(e.R, selected)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	case "*":
		return a.Mul(a, b)
	}
	panic("bad test expression")
}

func oracleAllows(a, b int64, op string) bool {
	if op == "*" {
		return true
	}
	if a == b {
		return op == "==" || op == ">=" || op == "<="
	}
	if a < b {
		return op == "!=" || op == "<" || op == "<="
	}
	return op == "!=" || op == ">" || op == ">="
}

// Enumerate physical rows only on tiny inputs. Check all constraints
// separately from the arithmetic at the very bottom of the recursion.
func oracleSum(tables [][]Row, edges []Edge, e *Expr) *big.Int {
	chosen := make([]Row, len(tables))
	answer := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			for j, edge := range edges {
				a := chosen[edge.Parent][edge.Left]
				b := chosen[j+1][edge.Right]
				if !oracleAllows(a, b, edge.Op) {
					return
				}
			}
			answer.Add(answer, oracleValue(e, chosen))
			return
		}
		for _, row := range tables[i] {
			chosen[i] = row
			visit(i + 1)
		}
	}
	visit(0)
	return answer
}

func checkSmall(t *testing.T, tables [][]Row, edges []Edge, e *Expr) {
	t.Helper()
	want := oracleSum(tables, edges, e)
	got, ok := Try(tables, edges, e)
	if !want.IsInt64() {
		if ok || got != 0 {
			t.Fatalf("overflowing sum %s returned (%d, %v)", want, got, ok)
		}
	} else if !ok || got != want.Int64() {
		t.Fatalf("got (%d, %v), expected %s for %v and %v", got, ok, want, tables, edges)
	}
}

func randomFormula(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 || r.Intn(4) == 0 {
		if r.Intn(3) == 0 {
			return testNumber(int64(r.Intn(7) - 3))
		}
		return testColumn(r.Intn(n), r.Intn(4))
	}
	op := [...]string{"+", "-", "*", "*"}[r.Intn(4)]
	return testBinary(op, randomFormula(r, n, depth-1), randomFormula(r, n, depth-1))
}

func TestSmallJoinTrees(t *testing.T) {
	r := rand.New(rand.NewSource(40729))
	ops := [...]string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 512; trial++ {
		n := 1 + r.Intn(5)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			tables[i] = make([]Row, 1+r.Intn(4))
			for j := range tables[i] {
				if j != 0 && r.Intn(4) == 0 {
					tables[i][j] = tables[i][j-1]
					continue
				}
				for k := range tables[i][j] {
					tables[i][j][k] = int64(r.Intn(7) - 3)
				}
			}
			if i > 0 {
				parent := r.Intn(i)
				if trial%5 == 0 {
					parent = 0
				}
				edges[i-1] = Edge{Parent: parent, Left: r.Intn(4), Op: ops[r.Intn(len(ops))], Right: r.Intn(4)}
			}
		}
		if trial%17 == 0 {
			tables[r.Intn(n)] = nil
		}
		e := randomFormula(r, n, 3)
		x := testColumn(r.Intn(n), r.Intn(4))
		switch trial % 8 {
		case 0:
			e = testNumber(1)
		case 1:
			e = testBinary("*", x, x)
		case 2:
			e = testBinary("-", e, e)
		case 3:
			e = testBinary("+", testBinary("*", x, e), testBinary("*", testBinary("-", x, testNumber(2)), e))
		case 4:
			e = testBinary("-", testNumber(-3), testBinary("*", e, x))
		}
		checkSmall(t, tables, edges, e)
	}
}

func TestTiesAndBranchReuse(t *testing.T) {
	rows := []Row{{1, -3, 0, 1}, {-1, 2, 1, 1}, {1, -3, 0, 1}, {0, 0, 2, 1}}
	stock := []Row{{-2, -2, -1, 0}, {1, 1, 1, 0}, {2, 2, 1, 0}, {-1, 3, 7, 0}}
	x := testColumn(0, 1)
	y := testColumn(1, 0)
	z := testColumn(2, 1)
	e := testBinary("*", testBinary("-", x, y), testBinary("+", z, testBinary("*", y, y)))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		for _, left := range []int{0, 3} {
			edges := []Edge{{Parent: 0, Left: left, Op: op, Right: 2}, {Parent: 1, Left: 0, Op: "<=", Right: 1}, {Parent: 0, Left: 0, Op: "!=", Right: 2}}
			tables := [][]Row{rows, stock, rows, stock}
			checkSmall(t, tables, edges, e)
			checkSmall(t, tables, edges, testNumber(-2))
		}
	}
	// Transitive equality permits replacing all three names by one key.
	equal := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 2}, {Parent: 1, Left: 2, Op: "==", Right: 0}}
	checkSmall(t, [][]Row{rows, stock, rows}, equal,
		testBinary("-", testColumn(0, 0), testColumn(2, 0)))
	// Seven sibling messages, including several different filters.
	star := [][]Row{rows, stock, stock, stock, stock, stock, stock, stock}
	checkSmall(t, star, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 2}, {Parent: 0, Left: 1, Op: "!=", Right: 1}, {Parent: 0, Left: 0, Op: "<", Right: 1}, {Parent: 0, Left: 0, Op: ">", Right: 1},
		{Parent: 0, Left: 1, Op: "<=", Right: 0}, {Parent: 0, Left: 1, Op: ">=", Right: 0}, {Parent: 0, Left: 0, Op: "==", Right: 2}}, testBinary("+", y, z))
}

func TestManyIndependentSelections(t *testing.T) {
	const min int64 = -1 << 63
	batch := make([]Row, 16384)
	tables := [][]Row{batch, batch, batch, batch}
	edges := []Edge{{Parent: 0, Left: 0, Op: "*", Right: 0}, {Parent: 1, Left: 0, Op: "*", Right: 0}, {Parent: 1, Left: 0, Op: "*", Right: 0}}
	// 2^56 selections, each worth -128. The product reaches MinInt64.
	got, ok := Try(tables, edges, testNumber(-128))
	if !ok || got != min {
		t.Fatalf("negative limit returned (%d, %v)", got, ok)
	}
	got, ok = Try(tables, edges, testNumber(128))
	if ok || got != 0 {
		t.Fatalf("positive overflow returned (%d, %v)", got, ok)
	}
	// All equal keys, five branches of 4096 choices and seven per tuple.
	part := batch[:4096]
	linked := [][]Row{part, part, part, part, part}
	links := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 1}, {Parent: 0, Left: 1, Op: "<=", Right: 2}, {Parent: 1, Left: 2, Op: ">=", Right: 3}, {Parent: 2, Left: 1, Op: "==", Right: 2}}
	got, ok = Try(linked, links, testNumber(7))
	if !ok || got != int64(7)<<60 {
		t.Fatalf("large tree returned (%d, %v)", got, ok)
	}
}

func TestSignedBoundaries(t *testing.T) {
	one := [][]Row{{{1, 0, 0, 0}}}
	minimum := testNumber(-8)
	for i := 0; i < 4; i++ {
		minimum = testBinary("*", minimum, testNumber(32768))
	}
	for _, e := range []*Expr{
		minimum,
		testBinary("+", minimum, testNumber(1)),
		testBinary("-", minimum, testNumber(1)),
		testBinary("*", minimum, testNumber(-1)),
		testBinary("*", minimum, testBinary("-", testNumber(0), testNumber(1))),
		testBinary("*", minimum, testNumber(0)),
	} {
		checkSmall(t, one, nil, e)
	}

	// A 32768 fourth power times four is 2^62. Exercise both prefix
	// accumulation and complement subtraction at the signed boundary.
	parents := []Row{{0, 0, 0, 0}, {1, 0, 0, 0}}
	children := []Row{{0, -4, 32768, 0}, {1, -4, 32768, 0}}
	q := testColumn(1, 2)
	square := testBinary("*", q, q)
	weight := testBinary("*", testColumn(1, 1), testBinary("*", square, square))
	ranked := testBinary("*", testColumn(0, 0), weight)
	checkSmall(t, [][]Row{parents, children}, []Edge{{Parent: 0, Left: 0, Op: ">=", Right: 0}}, ranked)
	checkSmall(t, [][]Row{parents, children}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, weight)
	positive := []Row{{0, 4, 32768, 0}, {1, 4, 32768, 0}}
	checkSmall(t, [][]Row{parents, positive}, []Edge{{Parent: 0, Left: 0, Op: ">=", Right: 0}}, ranked)
	// The children sum to 2^63 but each individual complement fits.
	checkSmall(t, [][]Row{parents, positive}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, ranked)
	complement := []Row{{0, -4, 32768, 0}, {1, 4, 32768, 0}, {2, 4, 32768, 0}}
	checkSmall(t, [][]Row{parents, complement}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, weight)
	huge := testBinary("*", square, square)
	checkSmall(t, [][]Row{parents, {{0, 0, 1000000, 0}}}, []Edge{{Parent: 0, Left: 0, Op: "*", Right: 0}}, huge)
	checkSmall(t, [][]Row{parents, {{0, 0, 1000000, 0}}}, []Edge{{Parent: 0, Left: 0, Op: "*", Right: 0}}, weight)
	checkSmall(t, [][]Row{parents, {{0, 0, 1000000, 0}}}, []Edge{{Parent: 0, Left: 0, Op: "*", Right: 0}}, testBinary("-", huge, huge))
}

func TestExpansionLimits(t *testing.T) {
	// Six distinct binary choices give the full 64 monomials.
	var expr *Expr
	for i := 0; i < 6; i++ {
		pair := testBinary("+", testColumn(i/2, 2*(i%2)), testColumn(i/2, 2*(i%2)+1))
		if expr == nil {
			expr = pair
		} else {
			expr = testBinary("*", expr, pair)
		}
	}
	rows := []Row{{1, -1, 2, 1}, {1, 2, -2, 1}, {-3, 1, 0, -1}}
	checkSmall(t, [][]Row{rows, rows, rows}, []Edge{{Parent: 0, Left: 0, Op: ">=", Right: 1}, {Parent: 1, Left: 1, Op: "!=", Right: 2}}, expr)

	// A balanced product of 48 references to the final field uses 95 nodes.
	layer := make([]*Expr, 48)
	for i := range layer {
		layer[i] = testColumn(0, 3)
	}
	for len(layer) > 1 {
		next := make([]*Expr, 0, (len(layer)+1)/2)
		for i := 0; i < len(layer); i += 2 {
			node := layer[i]
			if i+1 < len(layer) {
				node = testBinary("*", node, layer[i+1])
			}
			next = append(next, node)
		}
		layer = next
	}
	checkSmall(t, [][]Row{rows}, nil, layer[0])
}
