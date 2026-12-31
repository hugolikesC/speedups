package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func literal(v int64) *Expr              { return &Expr{Op: "int", Value: v} }
func column(i, f int) *Expr              { return &Expr{Op: "col", Table: i, Field: f} }
func binary(op string, l, r *Expr) *Expr { return &Expr{Op: op, L: l, R: r} }
func power(x *Expr, n int) *Expr {
	y := x
	for i := 1; i < n; i++ {
		y = binary("*", y, x)
	}
	return y
}

func exactValue(e *Expr, rows []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(rows[e.Table][e.Field])
	}
	a, b := exactValue(e.L, rows), exactValue(e.R, rows)
	switch e.Op {
	case "+":
		return new(big.Int).Add(a, b)
	case "-":
		return new(big.Int).Sub(a, b)
	case "*":
		return new(big.Int).Mul(a, b)
	}
	panic("unrecognized expression")
}

func matches(a int64, relation string, b int64) bool {
	switch relation {
	case "==":
		return a == b
	case "!=":
		return a != b
	case ">":
		return a > b
	case "<":
		return a < b
	case ">=":
		return a >= b
	case "<=":
		return a <= b
	case "*":
		return true
	}
	panic("unrecognized condition")
}

// Enumerate only tiny cases and evaluate the original tree at the leaves.
func exactSmall(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	selected := make([]Row, len(tables))
	sum := new(big.Int)
	var walk func(int)
	walk = func(i int) {
		if i == len(tables) {
			for j, edge := range edges {
				if !matches(selected[edge.Parent][edge.Left], edge.Op, selected[j+1][edge.Right]) {
					return
				}
			}
			sum.Add(sum, exactValue(expr, selected))
			return
		}
		for _, item := range tables[i] {
			selected[i] = item
			walk(i + 1)
		}
	}
	walk(0)
	return sum
}

func verifySmall(t *testing.T, tables [][]Row, edges []Edge, e *Expr) {
	t.Helper()
	frozen := make([][]Row, len(tables))
	for i, rows := range tables {
		frozen[i] = append([]Row(nil), rows...)
	}
	want := exactSmall(tables, edges, e)
	got, ok := Try(tables, edges, e)
	if want.IsInt64() {
		if !ok || got != want.Int64() {
			t.Fatalf("got (%d,%t), want %v for %v and %v", got, ok, want, tables, edges)
		}
	} else if ok || got != 0 {
		t.Fatalf("got (%d,%t) for out-of-range result %v", got, ok, want)
	}
	for i, rows := range tables {
		if len(rows) != len(frozen[i]) {
			t.Fatal("changed row count")
		}
		for j, v := range rows {
			if v != frozen[i][j] {
				t.Fatal("changed input row")
			}
		}
	}
}

func boundedFormula(r *rand.Rand, tables, depth int) *Expr {
	if depth == 0 || r.Intn(5) == 0 {
		if r.Intn(4) == 0 {
			return literal(int64(r.Intn(7) - 3))
		}
		return column(r.Intn(tables), r.Intn(4))
	}
	ops := [...]string{"+", "-", "*", "*"}
	return binary(ops[r.Intn(len(ops))], boundedFormula(r, tables, depth-1), boundedFormula(r, tables, depth-1))
}

func TestCheckedSmall(t *testing.T) {
	r := rand.New(rand.NewSource(380215))
	operators := [...]string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 420; trial++ {
		count := 1 + r.Intn(8)
		tables := make([][]Row, count)
		edges := make([]Edge, count-1)
		for i := range edges {
			edges[i] = Edge{Parent: r.Intn(i + 1), Left: r.Intn(4), Op: operators[(trial+i)%len(operators)], Right: r.Intn(4)}
			if trial%3 == 0 {
				edges[i].Left = 0
				edges[i].Right = 1
			}
		}
		for i := range tables {
			size := 1 + r.Intn(3)
			if count > 5 {
				size = 2
			}
			if trial%23 == 0 && i == count-1 {
				size = 0
			}
			rows := make([]Row, size)
			for j := range rows {
				for f := range rows[j] {
					rows[j][f] = int64(r.Intn(7) - 3)
				}
				if trial%3 == 0 && j == 0 {
					rows[j][0] = 0
					if i > 0 {
						switch edges[i-1].Op {
						case "!=", "<":
							rows[j][1] = 1
						case ">":
							rows[j][1] = -1
						default:
							rows[j][1] = 0
						}
					}
				} else if j > 0 && r.Intn(3) == 0 {
					rows[j] = rows[j-1]
				}
			}
			tables[i] = rows
		}
		x, y := column(0, 1), column(count-1, 2)
		formula := boundedFormula(r, count, 3)
		switch trial % 9 {
		case 0:
			formula = binary("*", binary("+", x, y), binary("-", x, y))
		case 1:
			formula = binary("-", binary("*", x, y), binary("*", y, x))
		case 2:
			formula = binary("+", power(x, 3), binary("*", y, column(count-1, 3)))
		case 3:
			formula = literal(-3)
		case 4:
			formula = binary("-", x, y)
		}
		verifySmall(t, tables, edges, formula)
	}
}

func TestBoundaryJoins(t *testing.T) {
	a := []Row{{-1, 3, 2, 0}, {-1, 3, 2, 0}, {4, -1, 0, 3}, {1, 0, 4, 2}}
	b := []Row{{3, 0, 4, 1}, {2, 1, 2, -1}, {5, 2, 4, -1}, {6, 1, -2, 3}}
	extremes := []Row{{-1, 1000000, -1000000}, {-1, -1000000, -1000000}, {0, 1000000, 1000000}, {1, -1000000, 1000000}}
	x, y := column(0, 1), column(1, 2)
	formula := binary("*", binary("-", x, y), binary("+", x, column(1, 1)))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		verifySmall(t, [][]Row{a, b}, []Edge{{Parent: 0, Left: 0, Op: op, Right: 3}}, formula)
		verifySmall(t, [][]Row{b, a}, []Edge{{Parent: 0, Left: 3, Op: op, Right: 0}}, formula)
		verifySmall(t, [][]Row{a[:1], b}, []Edge{{Parent: 0, Left: 0, Op: op, Right: 3}}, formula)
		verifySmall(t, [][]Row{a, b[:1]}, []Edge{{Parent: 0, Left: 0, Op: op, Right: 3}}, power(y, 3))
		verifySmall(t, [][]Row{a, extremes}, []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}, binary("*", y, column(1, 1)))
		verifySmall(t, [][]Row{a, extremes}, []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}, power(y, 2))
	}
	// A sibling removes the third parent key. Its oversized descendant
	// cannot participate, even though it initially matched a parent.
	parent := []Row{{1}, {2}, {3}}
	allowed := []Row{{2}, {1}}
	prices := []Row{{1, -2}, {2, 3}, {3, 1000000}}
	verifySmall(t, [][]Row{parent, allowed, prices}, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 0, Left: 0, Op: "==", Right: 0}}, power(column(2, 1), 4))
	// Exercise distinct terms and repeated adjacent projections.
	poly := literal(1)
	for i := 0; i < 6; i++ {
		pair := binary("+", column(i/2, i%2), column((i/2+1)%3, 2+i%2))
		poly = binary("*", poly, pair)
	}
	verifySmall(t, [][]Row{a, b, a}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 3}, {Parent: 1, Left: 2, Op: ">=", Right: 0}}, poly)
}

func TestCheckedArithmetic(t *testing.T) {
	limits := []int64{-1 << 63, -1<<63 + 1, -1 << 32, -1 << 31, -3, -1, 0, 1, 2, 1<<31 - 1, 1 << 32, 1<<63 - 2, 1<<63 - 1}
	for _, a := range limits {
		for _, b := range limits {
			x, y := big.NewInt(a), big.NewInt(b)
			check := func(got int64, ok bool, want *big.Int) {
				if ok != want.IsInt64() || (ok && got != want.Int64()) {
					t.Fatalf("arithmetic failure for %d and %d, got (%d,%t), exact %v", a, b, got, ok, want)
				}
			}
			v, ok := add64(a, b)
			check(v, ok, new(big.Int).Add(x, y))
			v, ok = sub64(a, b)
			check(v, ok, new(big.Int).Sub(x, y))
			v, ok = mul64(a, b)
			check(v, ok, new(big.Int).Mul(x, y))
		}
	}
}

func TestSignedOverflow(t *testing.T) {
	singleton := [][]Row{{{1000000, 0, -1}}}
	minimum := power(literal(-512), 7)
	for _, e := range []*Expr{
		minimum, binary("-", minimum, minimum), binary("-", literal(0), minimum),
		binary("*", minimum, literal(-1)), binary("-", minimum, literal(1)),
		binary("*", minimum, literal(0)), binary("+", minimum, minimum),
		power(column(0, 0), 4), binary("*", power(column(0, 0), 4), column(0, 1)),
		binary("-", power(column(0, 0), 4), power(column(0, 0), 4)),
	} {
		verifySmall(t, singleton, nil, e)
	}
	// The total fits but excluding the negative group leaves 10^19.
	charges := []Row{{0, 1000000, -5}, {1, 1000000, 5}, {2, 1000000, 5}}
	cost := binary("*", power(column(1, 1), 3), column(1, 2))
	verifySmall(t, [][]Row{{{0}, {1}}, charges}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, cost)
	// Neither parent asks for the full child total of 10^19. The two
	// requested buckets each fit and the opposite signs cancel.
	weighted := binary("*", column(0, 1), cost)
	verifySmall(t, [][]Row{{{1, 1}, {2, -1}}, charges[1:]}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, weighted)
	// An unrequested exclusion would overflow. The absent key selects
	// the full total, and key 1 selects only the first and last charges.
	verifySmall(t, [][]Row{{{3}, {1}}, charges}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, cost)
	verifySmall(t, [][]Row{{{1}, {2}}, charges[1:]}, []Edge{{Parent: 0, Left: 0, Op: ">=", Right: 0}}, cost)
	verifySmall(t, [][]Row{{{0}, {1}}, {{0, 1000000, 5}, {0, 1000000, 5}, {1, 1, 2}}}, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}}, cost)
	verifySmall(t, [][]Row{{{0}}, {{1}}}, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}}, power(literal(1000000), 4))
}

func TestAnalyticProducts(t *testing.T) {
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		rows := make([]Row, 128)
		for j := range rows {
			rows[j] = Row{3, -2, 1, 5}
		}
		tables[i] = rows
	}
	for _, op := range []string{"*", "=="} {
		for i := range edges {
			edges[i] = Edge{Parent: i, Left: 2, Op: op, Right: 2}
		}
		// 128^8 choices, each with value -6.
		value, ok := Try(tables, edges, binary("*", column(0, 0), column(7, 1)))
		if !ok || value != -6*(1<<56) {
			t.Fatalf("dense join got (%d,%t)", value, ok)
		}
		value, ok = Try(tables, edges, literal(-128))
		if !ok || value != -1<<63 {
			t.Fatalf("signed minimum got (%d,%t)", value, ok)
		}
		value, ok = Try(tables, edges, literal(128))
		if ok || value != 0 {
			t.Fatal("missed product overflow")
		}
	}

	const n = 1024
	a, b := make([]Row, n), make([]Row, n)
	for i := range a {
		a[i][0] = int64(n - 1 - i)
		b[i][1] = int64(i)
	}
	gap := binary("-", column(0, 0), column(1, 1))
	got, ok := Try([][]Row{a, b}, []Edge{{Parent: 0, Left: 0, Op: ">", Right: 1}}, gap)
	if !ok || got != n*(n-1)*(n+1)/6 {
		t.Fatalf("triangular sum got (%d,%t)", got, ok)
	}
}
