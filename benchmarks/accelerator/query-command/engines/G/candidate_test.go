package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func litG(v int64) *Expr                     { return &Expr{Op: "int", Value: v} }
func colG(table, field int) *Expr            { return &Expr{Op: "col", Table: table, Field: field} }
func opG(op string, left, right *Expr) *Expr { return &Expr{Op: op, L: left, R: right} }

func powerG(base *Expr, count int) *Expr {
	if count == 1 {
		return base
	}
	return opG("*", powerG(base, count/2), powerG(base, count-count/2))
}

func evalG(e *Expr, rows []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(rows[e.Table][e.Field])
	}
	a, b := evalG(e.L, rows), evalG(e.R, rows)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	default:
		return a.Mul(a, b)
	}
}

func acceptsG(a int64, op string, b int64) bool {
	switch op {
	case "==":
		return a == b
	case "!=":
		return a != b
	case "<":
		return a < b
	case "<=":
		return a <= b
	case ">":
		return a > b
	case ">=":
		return a >= b
	default:
		return op == "*"
	}
}

func bruteG(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	selected := make([]Row, len(tables))
	sum := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			sum.Add(sum, evalG(expr, selected))
			return
		}
		for _, row := range tables[i] {
			if i > 0 {
				edge := edges[i-1]
				if !acceptsG(selected[edge.Parent][edge.Left], edge.Op, row[edge.Right]) {
					continue
				}
			}
			selected[i] = row
			visit(i + 1)
		}
	}
	visit(0)
	return sum
}

func checkG(t *testing.T, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := bruteG(tables, edges, expr)
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("got %v, want %v, tables %v, edges %v", got, want, tables, edges)
	}
}

func randomExprG(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 || r.Intn(6) == 0 {
		if r.Intn(4) == 0 {
			return litG(int64(r.Intn(11) - 5))
		}
		return colG(r.Intn(n), r.Intn(4))
	}
	left := randomExprG(r, n, depth-1)
	right := left
	if r.Intn(4) != 0 {
		right = randomExprG(r, n, depth-1)
	}
	operators := [...]string{"+", "-", "*", "*"}
	return opG(operators[r.Intn(len(operators))], left, right)
}

func TestRandomTrees(t *testing.T) {
	r := rand.New(rand.NewSource(3917))
	ops := [...]string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 512; trial++ {
		n := 1 + r.Intn(8)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			size := 1 + r.Intn(3)
			tables[i] = make([]Row, size)
			for j := range tables[i] {
				for f := range tables[i][j] {
					tables[i][j][f] = int64(r.Intn(9) - 4)
				}
			}
			if i > 0 {
				e := Edge{Parent: r.Intn(i), Left: r.Intn(4), Op: ops[r.Intn(len(ops))], Right: r.Intn(4)}
				edges[i-1] = e
				if trial%2 == 0 && e.Op != "*" {
					// Ensure some nonempty paths in deep trees.
					target := tables[e.Parent][0][e.Left]
					switch e.Op {
					case "<", "!=":
						target++
					case ">":
						target--
					}
					tables[i][0][e.Right] = target
				}
			}
			if size > 1 && r.Intn(3) == 0 {
				tables[i][size-1] = tables[i][0]
			}
		}
		if trial%37 == 0 {
			tables[r.Intn(n)] = nil
		}
		checkG(t, tables, edges, randomExprG(r, n, 3))
	}
}

func TestThresholdsAndSigns(t *testing.T) {
	small := []Row{{-1000000, -3, 2, 1}, {0, 1, 3, 1}, {0, 1, 3, 1}, {1000000, 2, 1, -1}}
	large := []Row{{0, 5, 0, 0}, {-3, -5, 0, 0}, {1000000, 3, 0, 1}, {1, 4, 0, 1},
		{-1000000, 7, 0, 2}, {0, -2, 0, 3}, {8, -12, 0, 1}}
	gap := opG("-", colG(0, 1), colG(1, 1))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}
		for _, tables := range [][][]Row{{small, large}, {large, small}, {small, small}, {small[:1], large}, {small, large[:1]}} {
			checkG(t, tables, edges, litG(-7))
			checkG(t, tables, edges, opG("*", gap, gap))
		}
	}
	// The complete child sum is zero, yet its individual key sums matter.
	tables := [][]Row{{{0, 2, 0, 0}, {1, 3, 0, 0}}, {{0, 5, 0, 0}, {1, -5, 0, 0}}}
	for _, op := range []string{"==", "!="} {
		checkG(t, tables, []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}, opG("*", colG(0, 1), colG(1, 1)))
	}
	checkG(t, [][]Row{small[:1], large[:1]}, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}}, litG(9))
	checkG(t, [][]Row{small, nil}, []Edge{{Parent: 0, Left: 0, Op: "*", Right: 0}}, litG(-5))
}

func TestCorrelatedGroups(t *testing.T) {
	tables := [][]Row{
		{{5, 2, 0, 1}, {5, -1, 0, 4}, {-2, 4, 0, -1}},
		{{5, 1, 3, -4}, {5, 1, -3, 4}, {5, 1, -3, 4}, {-2, 0, 1, 1}, {-2, 0, 4, -1}},
		{{0, -1, 0, 0}, {1, 2, 0, 0}, {2, 6, 0, 0}},
		{{5, 0, 7, 1}, {-1, 0, 6, 0}},
		{{0, 1, 2, 3}, {3, 5, 7, 9}},
		{{4, 0, 2, 1}, {0, 1, 3, 5}, {-1, 2, 1, -1}},
	}
	edges := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 1, Left: 1, Op: "<=", Right: 0}, {Parent: 1, Left: 1, Op: "!=", Right: 3}, {Parent: 0, Left: 2, Op: "*", Right: 2}, {Parent: 4, Left: 0, Op: ">=", Right: 0}}
	product := opG("*", colG(1, 2), colG(1, 3))
	a := opG("*", product, opG("+", colG(0, 1), colG(2, 1)))
	b := opG("-", colG(5, 2), colG(3, 2))
	checkG(t, tables, edges, opG("*", a, b))
	checkG(t, tables, edges, opG("-", product, opG("*", colG(1, 3), colG(1, 2))))
	checkG(t, tables, edges, litG(1))
	// Six binomials exercise the maximum distributed width.
	var e = litG(1)
	for i := range tables {
		e = opG("*", e, opG("+", colG(i, 1), colG(i, 2)))
	}
	checkG(t, tables, edges, e)
}

func TestLargeIntermediateValues(t *testing.T) {
	rows := []Row{{0, 1000000, 0, 1}, {1, -1000000, 0, 2}, {1, 1, 1, 3}}
	checkG(t, [][]Row{rows}, nil, powerG(colG(0, 1), 47))
	checkG(t, [][]Row{rows}, nil, powerG(colG(0, 1), 48))
	boundary := opG("*", litG(-8), powerG(litG(32768), 4))
	checkG(t, [][]Row{rows[:1]}, nil, opG("*", boundary, litG(-1)))
	checkG(t, [][]Row{rows[:1]}, nil, opG("+", boundary, litG(-1)))
	for _, op := range []string{"!=", ">=", "<"} {
		e := opG("*", colG(0, 3), powerG(colG(1, 1), 11))
		checkG(t, [][]Row{rows, rows}, []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}, e)
	}
}

func TestAnalyticalProduct(t *testing.T) {
	// The same immutable input can supply eight independent row selections.
	rows := make([]Row, 1024)
	for i := range rows {
		rows[i] = Row{7, 1000000, 3, 1}
		if i%2 == 0 {
			rows[i][1] = -1000000
		}
	}
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = rows
		if i > 0 {
			edges[i-1] = Edge{Parent: i - 1, Left: 0, Op: "*", Right: 0}
		}
	}
	want := new(big.Int).Lsh(big.NewInt(-3), 80)
	got := Solve(tables, edges, litG(-3))
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("independent product got %v, want %v", got, want)
	}
	for i := range edges {
		edges[i].Op = "=="
	}
	e := opG("*", powerG(colG(0, 1), 2), powerG(colG(7, 1), 2))
	want.Exp(big.NewInt(1000000), big.NewInt(4), nil)
	want.Lsh(want, 80)
	got = Solve(tables, edges, e)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("equal-key product got %v, want %v", got, want)
	}
	got.SetInt64(0)
	again := Solve(tables, edges, e)
	if again == nil || again.Cmp(want) != 0 {
		t.Fatal("a prior result affected a fresh call")
	}
}
