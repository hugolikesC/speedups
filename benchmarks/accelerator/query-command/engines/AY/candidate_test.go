package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func testNum(v int64) *Expr               { return &Expr{Op: "int", Value: v} }
func testCol(t, f int) *Expr              { return &Expr{Op: "col", Table: t, Field: f} }
func testBin(op string, l, r *Expr) *Expr { return &Expr{Op: op, L: l, R: r} }

func testPower(x *Expr, degree int) *Expr {
	if degree == 1 {
		return x
	}
	left := degree / 2
	return testBin("*", testPower(x, left), testPower(x, degree-left))
}

// Evaluate the original expression on a single assignment using only big.Int.
func testEval(e *Expr, selected []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(selected[e.Table][e.Field])
	}
	l, r := testEval(e.L, selected), testEval(e.R, selected)
	switch e.Op {
	case "+":
		return l.Add(l, r)
	case "-":
		return l.Sub(l, r)
	case "*":
		return l.Mul(l, r)
	}
	panic("invalid expression")
}

// Field differences fit int64. Decide the relation from their sign.
func testAccept(e Edge, parent, child Row) bool {
	d := parent[e.Left] - child[e.Right]
	if d == 0 {
		return e.Op == "*" || e.Op == "==" || e.Op == "<=" || e.Op == ">="
	}
	if d < 0 {
		return e.Op == "*" || e.Op == "!=" || e.Op == "<" || e.Op == "<="
	}
	return e.Op == "*" || e.Op == "!=" || e.Op == ">" || e.Op == ">="
}

// Small cases only. Decode a mixed-radix counter into physical row indices.
func testBrute(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	count := 1
	for _, rows := range tables {
		count *= len(rows)
	}
	selected := make([]Row, len(tables))
	sum := new(big.Int)
next:
	for k := 0; k < count; k++ {
		n := k
		for i, rows := range tables {
			selected[i] = rows[n%len(rows)]
			n /= len(rows)
		}
		for i, e := range edges {
			if !testAccept(e, selected[e.Parent], selected[i+1]) {
				continue next
			}
		}
		sum.Add(sum, testEval(expr, selected))
	}
	return sum
}

func testCompare(t *testing.T, id int, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := testBrute(tables, edges, expr)
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("case %d on %v with %v got %v want %v", id, tables, edges, got, want)
	}
}

func testFormula(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 || r.Intn(5) == 0 {
		if r.Intn(4) == 0 {
			return testNum(int64(r.Intn(15) - 7))
		}
		return testCol(r.Intn(n), r.Intn(4))
	}
	l := testFormula(r, n, depth-1)
	right := l
	if r.Intn(5) != 0 {
		right = testFormula(r, n, depth-1)
	}
	return testBin([]string{"+", "-", "*"}[r.Intn(3)], l, right)
}

func TestRandomTrees(t *testing.T) {
	r := rand.New(rand.NewSource(63417))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 512; trial++ {
		n := 1 + r.Intn(8)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		budget := 256
		for i := range tables {
			limit := budget
			if limit > 5 {
				limit = 5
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
				// Keep one satisfying assignment in half the nonempty cases.
				if trial%2 == 0 {
					x := tables[e.Parent][0][e.Left]
					switch e.Op {
					case "<", "!=":
						x++
					case ">":
						x--
					}
					rows[0][e.Right] = x
				}
			}
			if len(rows) > 1 && r.Intn(3) == 0 {
				rows[len(rows)-1] = rows[0]
			}
			tables[i] = rows
		}
		if trial%19 == 0 {
			tables[r.Intn(n)] = nil
		}
		testCompare(t, trial, tables, edges, testFormula(r, n, 3))
	}
}

func TestBothIndexDirections(t *testing.T) {
	x, y := testCol(0, 1), testCol(1, 3)
	formulas := []*Expr{
		testNum(-2), x, y, testBin("*", y, y), testBin("*", y, testCol(1, 2)),
		testBin("-", testBin("*", x, y), testBin("+", x, y)),
	}
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		for _, size := range [][2]int{{5, 8}, {8, 5}, {5, 5}, {1, 17}, {17, 1}, {4, 4}} {
			for scenario := 0; scenario < 5; scenario++ {
				keys := []int64{-1000000, -2, -2, 0, 1000000, 4, -1, 7}
				p := make([]Row, size[0])
				c := make([]Row, size[1])
				for i := range p {
					j := i % len(keys)
					p[i] = Row{keys[j], keys[len(keys)-1-j]}
					if scenario != 0 {
						p[i][0] = 0
					}
				}
				for i := range c {
					j := i % len(keys)
					c[i] = Row{0, 0, keys[j], keys[j]}
					if scenario >= 2 {
						c[i][2] = int64(scenario - 3)
					}
				}
				for _, formula := range formulas {
					testCompare(t, scenario, [][]Row{p, c}, []Edge{{Parent: 0, Left: 0, Op: op, Right: 2}}, formula)
				}
			}
		}
	}
}

func TestWideExpansion(t *testing.T) {
	rows := []Row{{1, -2, 8, 3}, {2, 4, -1, -5}, {3, 7, 4, 9}}
	tables := [][]Row{rows, rows, rows, rows}
	edges := []Edge{{Parent: 0, Left: 0, Op: "<=", Right: 0}, {Parent: 0, Left: 1, Op: "!=", Right: 1}, {Parent: 1, Left: 2, Op: ">=", Right: 2}}
	var expr *Expr
	for i := 0; i < 6; i++ {
		// Twelve distinct fields yield 64 distinct signed monomials.
		pair := testBin("-", testCol(i/2, 2*(i%2)), testCol(i/2, 2*(i%2)+1))
		if i == 0 {
			expr = pair
		} else {
			expr = testBin("*", expr, pair)
		}
	}
	testCompare(t, 0, tables, edges, expr)
	testCompare(t, 1, tables, edges, testPower(testCol(3, 3), 48))
	z := testPower(testCol(1, 3), 13)
	testCompare(t, 2, tables, edges, testBin("-", testBin("+", z, testNum(-7)), z))
}

func TestOverflowAndCancellation(t *testing.T) {
	// The first product is exactly the smallest signed 64-bit value.
	minimum := testBin("*", testPower(testNum(1<<18), 3), testNum(-512))
	positive := testBin("*", minimum, testNum(-1))
	wide := testPower(testCol(1, 1), 9)
	formulas := []*Expr{
		minimum, positive, testBin("-", minimum, testNum(1)),
		testBin("+", positive, testNum(-1)), testBin("-", testNum(0), minimum),
		testBin("*", positive, minimum), testBin("-", testBin("+", wide, testNum(7)), wide),
		testBin("*", testBin("-", wide, testNum(1)), testCol(0, 0)),
		testBin("+", testBin("*", minimum, testCol(1, 0)), testBin("*", positive, testCol(1, 0))),
	}
	p := []Row{{1}, {2}, {2}, {-2}, {-3}}
	c := []Row{{1, 1000000}, {1, 1000000}, {2, -1000000}, {2, 1}, {-1, -1000000}, {-2, -3}}
	for _, e := range []Edge{{Op: "!="}, {Op: "=="}, {Op: "<"}, {Op: ">="}, {Op: "*"}} {
		for i, f := range formulas {
			testCompare(t, i, [][]Row{p, c}, []Edge{e}, f)
			testCompare(t, i, [][]Row{p[:1], c[:2]}, []Edge{e}, f)
		}
	}
}

func TestAnalyticProduct(t *testing.T) {
	rows := make([]Row, 16384)
	for i := range rows {
		rows[i] = Row{-1000000, 1}
	}
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = rows
		if i > 0 {
			edges[i-1] = Edge{Parent: i - 1, Op: "*"}
		}
	}
	// All 2^112 physical selections are valid even though all rows match.
	for i, expr := range []*Expr{testNum(-3), testCol(7, 0), testBin("*", testCol(0, 0), testCol(7, 0))} {
		perTuple := []int64{-3, -1000000, 1000000000000}[i]
		want := new(big.Int).Lsh(big.NewInt(perTuple), 112)
		got := Solve(tables, edges, expr)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("product %d got %v want %v", i, got, want)
		}
		got.SetInt64(0)
		if again := Solve(tables, edges, expr); again == nil || again.Cmp(want) != 0 {
			t.Fatalf("repeated product %d got %v want %v", i, again, want)
		}
	}
}

func TestGroupedProduct(t *testing.T) {
	rows := make([]Row, 1024)
	for i := range rows {
		if i%2 == 0 {
			rows[i] = Row{0, -1000000}
		} else {
			rows[i] = Row{1, 3}
		}
	}
	original := append([]Row(nil), rows...)
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = rows
		if i > 0 {
			edges[i-1] = Edge{Parent: i - 1, Op: "=="}
		}
	}
	// Each of the two keys contributes exactly 512^8 tuples.
	want := new(big.Int).Lsh(big.NewInt(1000000000000+9), 72)
	expr := testBin("*", testCol(0, 1), testCol(7, 1))
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("grouped product got %v want %v", got, want)
	}
	for i, row := range original {
		if rows[i] != row {
			t.Fatalf("changed input row %d", i)
		}
	}
}
