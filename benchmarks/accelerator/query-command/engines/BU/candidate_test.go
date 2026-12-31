package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func sampleLiteral(v int64) *Expr              { return &Expr{Op: "int", Value: v} }
func sampleColumn(i, f int) *Expr              { return &Expr{Op: "col", Table: i, Field: f} }
func sampleBinary(op string, l, r *Expr) *Expr { return &Expr{Op: op, L: l, R: r} }

// The reference interprets the original formula once per matching tuple.
func referenceValue(e *Expr, selected []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(selected[e.Table][e.Field])
	}
	x, y := referenceValue(e.L, selected), referenceValue(e.R, selected)
	switch e.Op {
	case "+":
		return x.Add(x, y)
	case "-":
		return x.Sub(x, y)
	case "*":
		return x.Mul(x, y)
	}
	panic("unknown expression")
}

func referenceMatch(op string, p, c int64) bool {
	switch op {
	case "*":
		return true
	case "==":
		return p == c
	case "!=":
		return p != c
	case "<":
		return p < c
	case "<=":
		return p <= c
	case ">":
		return p > c
	case ">=":
		return p >= c
	}
	panic("unknown comparison")
}

func referenceSum(tables [][]Row, edges []Edge, e *Expr) *big.Int {
	sum := new(big.Int)
	selected := make([]Row, len(tables))
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			sum.Add(sum, referenceValue(e, selected))
			return
		}
		for _, row := range tables[i] {
			if i != 0 {
				edge := edges[i-1]
				if !referenceMatch(edge.Op, selected[edge.Parent][edge.Left], row[edge.Right]) {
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

// Each small case here must succeed if its final answer fits.
func checkSmallSum(t *testing.T, trial int, tables [][]Row, edges []Edge, e *Expr) {
	t.Helper()
	want := referenceSum(tables, edges, e)
	got, ok := Try(tables, edges, e)
	if ok != want.IsInt64() || (ok && got != want.Int64()) || (!ok && got != 0) {
		t.Fatalf("case %d got (%d,%t) for exact sum %s with tables %v and edges %v", trial, got, ok, want, tables, edges)
	}
}

func sampleFormula(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 || r.Intn(5) == 0 {
		if r.Intn(3) == 0 {
			return sampleLiteral(int64(r.Intn(11) - 5))
		}
		return sampleColumn(r.Intn(n), r.Intn(4))
	}
	op := [...]string{"+", "-", "*"}[r.Intn(3)]
	return sampleBinary(op, sampleFormula(r, n, depth-1), sampleFormula(r, n, depth-1))
}

func TestCheckedRandom(t *testing.T) {
	r := rand.New(rand.NewSource(8052))
	ops := [...]string{"*", "==", "!=", "<", "<=", ">", ">="}
	for trial := 0; trial < 512; trial++ {
		n := 1 + r.Intn(6)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			rows := make([]Row, 1+r.Intn(3))
			for j := range rows {
				for f := range rows[j] {
					rows[j][f] = int64(r.Intn(7) - 3)
				}
			}
			if len(rows) > 1 && r.Intn(3) == 0 {
				rows[len(rows)-1] = rows[0]
			}
			tables[i] = rows
			if i > 0 {
				edges[i-1] = Edge{Parent: r.Intn(i), Left: r.Intn(4), Op: ops[(trial+i)%len(ops)], Right: r.Intn(4)}
			}
		}
		if trial%23 == 0 {
			tables[r.Intn(n)] = nil
		}
		e := sampleFormula(r, n, 3)
		a, b := r.Intn(n), r.Intn(n)
		switch trial % 9 {
		case 0:
			e = sampleBinary("-", sampleBinary("*", sampleColumn(a, 1), sampleColumn(a, 1)), sampleColumn(b, 0))
		case 1:
			e = sampleBinary("-", sampleBinary("*", sampleColumn(a, 2), sampleColumn(b, 1)), sampleBinary("*", sampleColumn(b, 1), sampleColumn(a, 2)))
		case 2:
			e = sampleLiteral(-3)
		}
		checkSmallSum(t, trial, tables, edges, e)
	}
}

func TestCheckedJoinOrientations(t *testing.T) {
	short := []Row{{-2, 3}, {0, -1}, {0, -1}, {2, 5}}
	long := []Row{{-3, -2}, {-2, 4}, {-1, 3}, {0, -5}, {1, 4}, {2, 5}, {3, -1}}
	expr := sampleBinary("*", sampleBinary("+", sampleColumn(0, 1), sampleLiteral(2)), sampleBinary("-", sampleColumn(1, 1), sampleColumn(1, 0)))
	for layout := 0; layout < 2; layout++ {
		if layout == 1 {
			short = []Row{{900000, 4}, {-1000000, 0}, {13, -4}, {13, -4}}
			long = []Row{{999999, 5}, {14, 2}, {-1000000, -2}, {13, 4}, {820, -5}, {-333333, 2}, {1000000, -4}}
		}
		for i, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
			edges := []Edge{{Op: op}}
			checkSmallSum(t, i, [][]Row{short, long}, edges, expr)
			checkSmallSum(t, i, [][]Row{long, short}, edges, expr)
			checkSmallSum(t, i, [][]Row{long, long}, edges, expr)
		}
	}
}

func TestCheckedFormulaLimits(t *testing.T) {
	// A balanced product of 48 leaves uses all 95 syntax nodes.
	var power func(int) *Expr
	power = func(n int) *Expr {
		if n == 1 {
			return sampleColumn(0, 3)
		}
		return sampleBinary("*", power(n/2), power(n-n/2))
	}
	checkSmallSum(t, 0, [][]Row{{{0, 0, 0, -1}, {}, {0, 0, 0, 1}}}, nil, power(48))

	// Six different sums give 64 distinct products before aggregation.
	tables := make([][]Row, 6)
	edges := make([]Edge, 5)
	var expr *Expr
	for i := range tables {
		tables[i] = []Row{{1, -2, 3}, {2, 4, 1}}
		term := sampleBinary("+", sampleColumn(i, 1), sampleColumn(i, 2))
		if i == 0 {
			expr = term
		} else {
			expr = sampleBinary("*", expr, term)
			edges[i-1] = Edge{Parent: (i - 1) / 2, Op: ">="}
		}
	}
	checkSmallSum(t, 1, tables, edges, expr)
	for i := range edges {
		edges[i].Op = "*"
	}
	checkSmallSum(t, 2, tables, edges, expr)
}

func TestCheckedComponents(t *testing.T) {
	tables := [][]Row{
		{{1, 3}, {1, 3}, {2, -2}},
		{{1, 1}, {2, 4}, {2, 3}},
		{{3, 2}, {-2, -1}},
		{{0, 2}, {1, 3}, {3, 4}},
		{{4}, {2}, {-1}},
		{{0}, {1}},
	}
	edges := []Edge{
		{Parent: 0, Op: "=="},
		{Parent: 1, Op: "*"},
		{Parent: 2, Op: ">="},
		{Parent: 0, Op: "!=", Left: 1},
		{Parent: 2, Op: "*"},
	}
	f := sampleBinary("+", sampleColumn(0, 1), sampleColumn(1, 1))
	g := sampleBinary("-", sampleColumn(2, 0), sampleColumn(3, 1))
	e := sampleBinary("*", sampleBinary("+", f, g), sampleBinary("-", f, g))
	checkSmallSum(t, 0, tables, edges, e)
	for i := range tables {
		saved := tables[i]
		tables[i] = nil
		checkSmallSum(t, i+1, tables, edges, e)
		tables[i] = saved
	}
}

func TestCheckedHugeMultiplicity(t *testing.T) {
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = make([]Row, 128)
		for j := range tables[i] {
			tables[i][j][0] = int64(j % 2)
		}
		if i > 0 {
			edges[i-1] = Edge{Parent: i - 1, Op: "*"}
		}
	}
	// 128^8 = 2^56 choices, each contributing the same constant.
	if v, ok := Try(tables, edges, sampleLiteral(37)); !ok || v != int64(37)<<56 {
		t.Fatalf("independent choices gave (%d,%t)", v, ok)
	}
	if v, ok := Try(tables, edges, sampleLiteral(128)); ok || v != 0 {
		t.Fatalf("positive overflow gave (%d,%t)", v, ok)
	}
	if v, ok := Try(tables, edges, sampleLiteral(-128)); !ok || v != -1<<63 {
		t.Fatalf("minimum signed answer gave (%d,%t)", v, ok)
	}
	for i := range edges {
		edges[i].Op = "=="
	}
	// Two shared keys, each with 64 physical choices in every table.
	if v, ok := Try(tables, edges, sampleLiteral(1)); !ok || v != 1<<49 {
		t.Fatalf("equal keys gave (%d,%t)", v, ok)
	}
	for i := range edges {
		edges[i].Op = "*"
	}
	for i := range tables {
		tables[i] = make([]Row, 256)
	}
	for j := range tables[7] {
		tables[7][j][1] = 2*int64(j%2) - 1
	}
	// 2^64 choices cancel before the unused multiplicities need storage.
	if v, ok := Try(tables, edges, sampleColumn(7, 1)); !ok || v != 0 {
		t.Fatalf("zero marginal sum gave (%d,%t)", v, ok)
	}
}

func TestCheckedExtremes(t *testing.T) {
	minExpr := func() *Expr {
		return sampleBinary("*", sampleBinary("*", sampleLiteral(-65536), sampleLiteral(65536)), sampleBinary("*", sampleLiteral(65536), sampleLiteral(32768)))
	}
	maxExpr := sampleBinary("-", sampleLiteral(-1), minExpr())
	one := [][]Row{{{1000000}}}
	for i, e := range []*Expr{
		minExpr(), maxExpr,
		sampleBinary("-", minExpr(), minExpr()),
		sampleBinary("*", minExpr(), sampleLiteral(-1)),
		sampleBinary("-", sampleLiteral(0), minExpr()),
		sampleBinary("-", minExpr(), sampleLiteral(1)),
		sampleBinary("+", maxExpr, sampleLiteral(1)),
		sampleBinary("*", minExpr(), sampleLiteral(0)),
	} {
		checkSmallSum(t, i, one, nil, e)
	}
	fourth := func() *Expr {
		return sampleBinary("*", sampleBinary("*", sampleColumn(0, 0), sampleColumn(0, 0)), sampleBinary("*", sampleColumn(0, 0), sampleColumn(0, 0)))
	}
	checkSmallSum(t, 9, one, nil, sampleBinary("-", fourth(), fourth()))
	checkSmallSum(t, 10, one, nil, fourth())
	// The child monomial contributes 2^62 times the sign of field two.
	square := sampleBinary("*", sampleColumn(1, 1), sampleColumn(1, 1))
	term := sampleBinary("*", square, sampleBinary("*", sampleColumn(1, 1), sampleColumn(1, 2)))
	pos0, pos1, pos2 := Row{0, 65536, 16384}, Row{1, 65536, 16384}, Row{2, 65536, 16384}
	neg0 := Row{0, 65536, -16384}
	checkSmallSum(t, 11, [][]Row{{{1}, {2}}, {pos0, pos1}}, []Edge{{Op: ">"}}, term)
	checkSmallSum(t, 12, [][]Row{{{0}, {1}, {2}}, {neg0, pos1, pos2}}, []Edge{{Op: "!="}}, term)
	checkSmallSum(t, 13, [][]Row{{{2}}, {neg0, pos1}}, []Edge{{Op: ">"}}, term)
	checkSmallSum(t, 14, [][]Row{{{0}}, {{0, 65536, -32768}}}, []Edge{{Op: "=="}}, term)
}

func TestCheckedArithmetic(t *testing.T) {
	xs := []int64{-1 << 63, -1<<63 + 1, -1 << 32, -1 << 31, -2, -1, 0, 1, 2, 1<<31 - 1, 1 << 31, 1 << 32, 1<<63 - 1}
	for _, a := range xs {
		for _, b := range xs {
			x, y := big.NewInt(a), big.NewInt(b)
			check := func(op string, want *big.Int, got int64, ok bool) {
				t.Helper()
				if ok != want.IsInt64() || (ok && got != want.Int64()) {
					t.Fatalf("%d %s %d gave (%d,%t), exact %s", a, op, b, got, ok, want)
				}
			}
			got, ok := checkedAdd(a, b)
			check("+", new(big.Int).Add(x, y), got, ok)
			got, ok = checkedSub(a, b)
			check("-", new(big.Int).Sub(x, y), got, ok)
			got, ok = checkedMul(a, b)
			check("*", new(big.Int).Mul(x, y), got, ok)
		}
	}
}
