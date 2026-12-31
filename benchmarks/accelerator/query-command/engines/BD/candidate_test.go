package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func groupLiteral(v int64) *Expr {
	return &Expr{Op: "int", Value: v}
}

func groupColumn(i, j int) *Expr {
	return &Expr{Op: "col", Table: i, Field: j}
}

func groupBinary(op string, left, right *Expr) *Expr {
	return &Expr{Op: op, L: left, R: right}
}

func groupPower(base *Expr, degree int) *Expr {
	if degree == 1 {
		return base
	}
	return groupBinary("*", groupPower(base, degree/2), groupPower(base, degree-degree/2))
}

func groupMatches(op string, left, right int64) bool {
	switch op {
	case "*":
		return true
	case "==":
		return left == right
	case "!=":
		return left != right
	case "<":
		return left < right
	case "<=":
		return left <= right
	case ">":
		return left > right
	case ">=":
		return left >= right
	}
	panic("unknown comparison")
}

func groupValue(e *Expr, tuple []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(tuple[e.Table][e.Field])
	}
	a, b := groupValue(e.L, tuple), groupValue(e.R, tuple)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	case "*":
		return a.Mul(a, b)
	}
	panic("unknown expression")
}

// Enumerate physical rows only on tiny examples. Interpret the original
// expression after the final choice without collecting any products.
func groupBrute(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	tuple := make([]Row, len(tables))
	total := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tuple) {
			total.Add(total, groupValue(expr, tuple))
			return
		}
		for _, row := range tables[i] {
			if i != 0 {
				e := edges[i-1]
				if !groupMatches(e.Op, tuple[e.Parent][e.Left], row[e.Right]) {
					continue
				}
			}
			tuple[i] = row
			visit(i + 1)
		}
	}
	visit(0)
	return total
}

func groupCheck(t *testing.T, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := groupBrute(tables, edges, expr)
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("tables %v edges %v got %v want %v", tables, edges, got, want)
	}
}

func TestGroupedRandom(t *testing.T) {
	rng := rand.New(rand.NewSource(731915))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 448; trial++ {
		n := 1 + rng.Intn(6)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			rows := make([]Row, 1+rng.Intn(3))
			for j := range rows {
				for field := range rows[j] {
					rows[j][field] = int64(rng.Intn(7) - 3)
				}
			}
			if len(rows) > 1 && (trial+i)%3 == 0 {
				rows[1] = rows[0]
			}
			tables[i] = rows
			if i > 0 {
				edges[i-1] = Edge{
					Parent: rng.Intn(i), Left: rng.Intn(4),
					Op: ops[(trial+3*i)%len(ops)], Right: rng.Intn(4),
				}
			}
		}
		if trial%17 == 0 {
			tables[rng.Intn(n)] = nil
		}
		x := groupColumn(n-1, rng.Intn(4))
		y := groupColumn(0, rng.Intn(4))
		z := groupColumn(rng.Intn(n), rng.Intn(4))
		k := groupLiteral(int64(rng.Intn(15) - 7))
		a := groupBinary("+", x, k)
		b := groupBinary("-", y, z)
		expr := groupBinary("*", a, b)
		switch trial % 8 {
		case 0:
			expr = k
		case 1:
			expr = groupBinary("+", groupPower(x, 2), groupBinary("*", y, z))
		case 2:
			expr = groupBinary("-", expr, expr)
		case 3:
			expr = groupBinary("-", groupPower(x, 5), a)
		case 4:
			expr = groupBinary("*", groupBinary("+", x, y), groupBinary("-", x, y))
		case 5:
			expr = groupBinary("+", expr, groupBinary("-", z, x))
		case 6:
			expr = groupBinary("*", groupPower(a, 2), groupPower(b, 2))
		}
		groupCheck(t, tables, edges, expr)
	}
}

func TestGroupedBoundaries(t *testing.T) {
	left := []Row{{2, -1000000}, {-3, -1}, {-3, -1}, {4, 0}, {7, 1000000}}
	right := []Row{{2, 1000000, -1000000}, {3, -999999, 0}, {3, -999999, 0}, {1, 4, 1000000}}
	x, y := groupColumn(0, 0), groupColumn(1, 1)
	wide := groupBinary("*", x, groupBinary("+", groupPower(y, 5), groupLiteral(-3)))
	expr := groupBinary("-", wide, groupBinary("-", y, x))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		edges := []Edge{{Parent: 0, Left: 1, Op: op, Right: 2}}
		groupCheck(t, [][]Row{left[1:3], right}, edges, expr)
		for _, children := range [][]Row{right, right[1:3], {{1, -3, 17}}, nil} {
			groupCheck(t, [][]Row{left, children}, edges, expr)
			groupCheck(t, [][]Row{left, children}, edges, groupLiteral(1))
		}
	}
}

func TestGroupedBranches(t *testing.T) {
	tables := [][]Row{
		{{0, 1}, {1, 2}, {1, 2}, {2, -1}},
		{{0, 3}, {1, 4}, {1, 6}, {2, 8}},
		{{2, -2}, {1, 5}, {3, 7}},
		{{4, 1}, {4, -1}, {6, 3}},
		{{1, 3}, {2, -1}},
	}
	edges := []Edge{
		{Parent: 0, Op: "=="},
		{Parent: 0, Op: "!=", Left: 1},
		{Parent: 1, Op: "==", Left: 1},
		{Parent: 2, Op: "<="},
	}
	// Six binomials exercise the full 64-term distribution.
	var expr *Expr
	for i := 0; i < 6; i++ {
		pair := groupBinary("+", groupColumn(i%5, 1), groupColumn((i+1)%5, 0))
		if expr == nil {
			expr = pair
		} else {
			expr = groupBinary("*", expr, pair)
		}
	}
	groupCheck(t, tables, edges, expr)
	groupCheck(t, tables, edges, groupLiteral(1))
	tables[3] = []Row{{11, -4}}
	groupCheck(t, tables, edges, groupLiteral(-1))
}

func TestGroupedLargeProduct(t *testing.T) {
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	var expr *Expr
	// Two choices of common key, then 256 independent copies per table.
	want, count := big.NewInt(2), big.NewInt(2)
	for i := range tables {
		value := int64(1000000)
		if i == 0 {
			value = -value
		}
		tables[i] = make([]Row, 512)
		for j := range tables[i] {
			tables[i][j] = Row{int64(j % 2), value}
		}
		if i == 0 {
			expr = groupColumn(i, 1)
		} else {
			edges[i-1] = Edge{Parent: (i - 1) / 2, Op: "=="}
			expr = groupBinary("*", expr, groupColumn(i, 1))
		}
		want.Mul(want, big.NewInt(256*value))
		count.Mul(count, big.NewInt(256))
	}
	if got := Solve(tables, edges, expr); got == nil || got.Cmp(want) != 0 {
		t.Fatalf("product got %v want %v", got, want)
	}
	if got := Solve(tables, edges, groupLiteral(1)); got == nil || got.Cmp(count) != 0 {
		t.Fatalf("multiplicity got %v want %v", got, count)
	}
}

func TestGroupedOverflowAndCancellation(t *testing.T) {
	tables := [][]Row{{{-1000000, 1000000}}}
	x, y := groupColumn(0, 0), groupColumn(0, 1)
	groupCheck(t, tables, nil, groupPower(x, 48))
	groupCheck(t, tables, nil, groupPower(groupLiteral(-1000000), 47))
	cancel := groupBinary("-", groupPower(x, 22), groupPower(y, 22))
	groupCheck(t, tables, nil, groupBinary("+", cancel, groupLiteral(-9)))
}

func TestGroupedIndependentReplies(t *testing.T) {
	// The same physical table supplies two independently chosen rows.
	rows := []Row{{2, 17}, {2, 19}, {5, -11}}
	tables := [][]Row{rows, rows}
	edges := []Edge{{Parent: 0, Op: "<="}}
	x, y := groupColumn(0, 1), groupColumn(1, 1)
	expr := groupBinary("*", groupBinary("-", x, y), groupLiteral(-1000000))
	want := groupBrute(tables, edges, expr)
	first := Solve(tables, edges, expr)
	second := Solve(tables, edges, expr)
	if first == nil || second == nil || first.Cmp(want) != 0 {
		t.Fatalf("first result got %v want %v", first, want)
	}
	first.SetInt64(0)
	if second.Cmp(want) != 0 || rows[0] != (Row{2, 17}) || rows[1] != (Row{2, 19}) || rows[2] != (Row{5, -11}) {
		t.Fatal("aliased answers or modified input rows")
	}
}
