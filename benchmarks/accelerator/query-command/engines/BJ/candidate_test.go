package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func lit64(x int64) *Expr                  { return &Expr{Op: "int", Value: x} }
func field64(t, f int) *Expr               { return &Expr{Op: "col", Table: t, Field: f} }
func binary64(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

func oracleMatch(op string, a, b int64) bool {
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
	case "*":
		return true
	}
	panic("invalid comparison")
}

func oracleValue(e *Expr, rows []Row) *big.Int {
	switch e.Op {
	case "col":
		return big.NewInt(rows[e.Table][e.Field])
	case "int":
		return big.NewInt(e.Value)
	}
	left, right := oracleValue(e.L, rows), oracleValue(e.R, rows)
	switch e.Op {
	case "+":
		return left.Add(left, right)
	case "-":
		return left.Sub(left, right)
	case "*":
		return left.Mul(left, right)
	}
	panic("invalid expression")
}

// This oracle enumerates physical tuples only for the small fixtures.
func oracleSum(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	selected := make([]Row, len(tables))
	total := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			total.Add(total, oracleValue(expr, selected))
			return
		}
		for _, row := range tables[i] {
			if i > 0 {
				e := edges[i-1]
				if !oracleMatch(e.Op, selected[e.Parent][e.Left], row[e.Right]) {
					continue
				}
			}
			selected[i] = row
			visit(i + 1)
		}
	}
	visit(0)
	return total
}

func checkSmall64(t *testing.T, id int, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := oracleSum(tables, edges, expr)
	got, ok := Try(tables, edges, expr)
	if !ok || !want.IsInt64() || got != want.Int64() {
		t.Fatalf("case %d got (%d, %t), want %s on %v with %v", id, got, ok, want, tables, edges)
	}
}

func TestCheckedSmallTrees(t *testing.T) {
	rng := rand.New(rand.NewSource(720481))
	ops := [...]string{"==", "!=", "<", "<=", ">", ">=", "*"}
	arithmetic := [...]string{"+", "-", "*"}
	signed := func() int64 { return int64(rng.Intn(9) - 4) }
	for trial := 0; trial < 560; trial++ {
		n := 1 + rng.Intn(5)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			rows := make([]Row, 1+rng.Intn(4))
			for j := range rows {
				rows[j] = Row{signed(), signed(), signed(), signed()}
				if j > 0 && rng.Intn(3) == 0 {
					rows[j] = rows[j-1]
				}
			}
			tables[i] = rows
			if i > 0 {
				edges[i-1] = Edge{Parent: rng.Intn(i), Left: rng.Intn(4), Op: ops[(trial+i)%len(ops)], Right: rng.Intn(4)}
			}
		}
		if trial%19 == 0 {
			tables[rng.Intn(n)] = []Row{}
		}
		var formula func(int) *Expr
		formula = func(depth int) *Expr {
			if depth == 0 || rng.Intn(5) == 0 {
				if rng.Intn(4) == 0 {
					return lit64(signed())
				}
				return field64(rng.Intn(n), rng.Intn(4))
			}
			return binary64(arithmetic[rng.Intn(3)], formula(depth-1), formula(depth-1))
		}
		expr := formula(3)
		a, b := rng.Intn(n), rng.Intn(4)
		x := field64(a, b)
		switch trial % 5 {
		case 0:
			expr = binary64("*", expr, binary64("*", x, x))
		case 1:
			expr = binary64("-", binary64("+", expr, x), field64(a, b))
		case 2:
			expr = binary64("*", expr, binary64("-", lit64(-2), x))
		case 3:
			expr = binary64("-", lit64(0), expr)
		}
		checkSmall64(t, trial, tables, edges, expr)
	}
}

func TestCheckedComparisonRanks(t *testing.T) {
	a := []Row{{-1000000, -1}, {0, 4}, {0, 4}, {1000000, -7}}
	b := []Row{{-1000000, 2}, {-3, -4}, {0, -5}, {0, 7}, {9, 2}, {1000000, 1}}
	for i, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}
		expr := binary64("*", binary64("-", field64(0, 1), lit64(1)), field64(1, 1))
		checkSmall64(t, i, [][]Row{a, b}, edges, expr)
		checkSmall64(t, i, [][]Row{b, a}, edges, expr)
		checkSmall64(t, i, [][]Row{a, a}, edges, expr)
		checkSmall64(t, i, [][]Row{a, b[:2]}, edges, expr)
		checkSmall64(t, i, [][]Row{a[1:3], b[:2]}, edges, lit64(-3))
	}
}

func TestCheckedArithmeticEndpoints(t *testing.T) {
	const min int64 = -1 << 63
	const max int64 = 1<<63 - 1
	values := []int64{min, min + 1, -1 << 32, -1<<31 - 1, -1 << 31, -2, -1, 0, 1, 2,
		1<<31 - 1, 1 << 31, 1 << 32, max - 1, max}
	for _, a := range values {
		for _, b := range values {
			for _, test := range []struct {
				name   string
				native func(int64, int64) (int64, bool)
				exact  func(*big.Int, *big.Int, *big.Int) *big.Int
			}{
				{"add", add64, (*big.Int).Add},
				{"subtract", sub64, (*big.Int).Sub},
				{"multiply", mul64, (*big.Int).Mul},
			} {
				want := test.exact(new(big.Int), big.NewInt(a), big.NewInt(b))
				got, ok := test.native(a, b)
				if ok != want.IsInt64() || (ok && got != want.Int64()) || (!ok && got != 0) {
					t.Fatalf("%s(%d, %d) gave (%d, %t), exact value %s", test.name, a, b, got, ok, want)
				}
			}
		}
	}
}

func TestCheckedDistribution(t *testing.T) {
	// Six independent binary choices produce 64 distinct monomials.
	tables := make([][]Row, 6)
	var edges []Edge
	var expr *Expr
	for i := range tables {
		tables[i] = []Row{{-1, 2, 1}, {2, 3, 0}, {1, -2, 1}}
		part := binary64("-", field64(i, 0), field64(i, 1))
		if i == 0 {
			expr = part
			continue
		}
		edges = append(edges, Edge{Parent: (i - 1) / 2, Left: 2, Op: []string{"*", "==", "!=", ">=", "<="}[i-1], Right: 2})
		expr = binary64("*", expr, part)
	}
	checkSmall64(t, 64, tables, edges, expr)

	// All 48 leaves refer to the same field. The balanced tree stays shallow.
	var power func(int) *Expr
	power = func(n int) *Expr {
		if n == 1 {
			return field64(0, 0)
		}
		return binary64("*", power(n/2), power(n-n/2))
	}
	checkSmall64(t, 48, [][]Row{{{-1}, {0}, {1}, {-1}}}, nil, power(48))
}

func TestCheckedHugeProducts(t *testing.T) {
	const min int64 = -1 << 63
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = make([]Row, 128)
		if i != 0 {
			edges[i-1] = Edge{Parent: (i - 1) / 2, Left: 0, Op: "*", Right: 0}
		}
	}
	// There are 128^8 = 2^56 matching tuples. All fields are zero.
	for _, op := range []string{"*", "==", ">=", "<="} {
		for i := range edges {
			edges[i].Op = op
		}
		for _, test := range []struct {
			weight, want int64
			ok           bool
		}{{1, 1 << 56, true}, {-128, min, true}, {128, 0, false}} {
			got, ok := Try(tables, edges, lit64(test.weight))
			if got != test.want || ok != test.ok {
				t.Fatalf("%s weight %d gave (%d, %t), want (%d, %t)", op, test.weight, got, ok, test.want, test.ok)
			}
		}
	}
	// Even the multiplicity alone now exceeds the positive signed range.
	for i := range tables {
		tables[i] = make([]Row, 256)
	}
	if got, ok := Try(tables, edges, lit64(1)); ok || got != 0 {
		t.Fatalf("accepted 2^64 as (%d, %t)", got, ok)
	}
	if got, ok := Try(tables, edges, binary64("-", field64(2, 1), field64(2, 1))); !ok || got != 0 {
		t.Fatalf("cancelled expression gave (%d, %t)", got, ok)
	}
}

func TestCheckedMinAndComplements(t *testing.T) {
	minimum := lit64(-8)
	for i := 0; i < 4; i++ {
		minimum = binary64("*", minimum, lit64(32768))
	}
	one := [][]Row{{{1}}}
	checkSmall64(t, 1, one, nil, minimum)
	checkSmall64(t, 2, one, nil, binary64("*", minimum, lit64(0)))
	checkSmall64(t, 3, one, nil, binary64("-", minimum, minimum))
	for _, expr := range []*Expr{
		binary64("-", lit64(0), minimum),
		binary64("*", minimum, lit64(-1)),
		binary64("+", minimum, lit64(-1)),
	} {
		if got, ok := Try(one, nil, expr); ok || got != 0 {
			t.Fatalf("out-of-range expression gave (%d, %t)", got, ok)
		}
	}

	// Each child contributes plus or minus 2^62. For != the total fits,
	// but removing the negative bucket requires a positive 2^63.
	expr := field64(1, 2)
	for i := 0; i < 4; i++ {
		expr = binary64("*", expr, field64(1, 1))
	}
	for _, tc := range []struct {
		op            string
		parent, child []Row
	}{
		{"!=", []Row{{0}, {1}, {2}}, []Row{{0, 32768, -4}, {1, 32768, 4}, {2, 32768, 4}}},
		{">", []Row{{1}, {2}}, []Row{{0, 32768, 4}, {1, 32768, 4}}},
	} {
		tables := [][]Row{tc.parent, tc.child}
		edges := []Edge{{Parent: 0, Left: 0, Op: tc.op, Right: 0}}
		if oracleSum(tables, edges, expr).IsInt64() {
			t.Fatal("bad overflow fixture")
		}
		if got, ok := Try(tables, edges, expr); ok || got != 0 {
			t.Fatalf("accepted %s overflow as (%d, %t)", tc.op, got, ok)
		}
	}
}

func TestCheckedZeroFactors(t *testing.T) {
	fourth := func(table, field int) *Expr {
		x := field64(table, field)
		square := binary64("*", x, x)
		return binary64("*", square, square)
	}
	// The excluded row would contribute 10^24 if the filter were applied late.
	parent := []Row{{7}, {7}}
	child := []Row{{7, 1000000}, {8, 2}, {9, -1}}
	checkSmall64(t, 1, [][]Row{parent, child}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, fourth(1, 1))
	checkSmall64(t, 2, [][]Row{parent, child[:1]}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, fourth(1, 1))

	// A later field can zero an arbitrarily large intermediate product.
	rows := []Row{{1000000, 0}, {-3, -2}, {1, 1}}
	checkSmall64(t, 3, [][]Row{rows}, nil, binary64("*", fourth(0, 0), field64(0, 1)))
	if got, ok := Try([][]Row{rows}, nil, fourth(0, 0)); ok || got != 0 {
		t.Fatalf("accepted fourth power overflow as (%d, %t)", got, ok)
	}

	// Equalities along the entire path identify both fourth powers.
	tables := [][]Row{{{1000000}}, {{0, 1000000}}, {{0, 0, 1000000}}}
	edges := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 1}, {Parent: 1, Left: 1, Op: "==", Right: 2}}
	checkSmall64(t, 4, tables, edges, binary64("-", fourth(0, 0), fourth(2, 2)))

	// Earlier independent factors would overflow before reaching the zero sum.
	tables = [][]Row{{{1000000}}, {{1000000}}, {{1}, {-1}}}
	edges = []Edge{{Parent: 0, Left: 0, Op: "*", Right: 0}, {Parent: 0, Left: 0, Op: "*", Right: 0}}
	x := binary64("*", field64(0, 0), field64(1, 0))
	checkSmall64(t, 5, tables, edges, binary64("*", binary64("*", x, x), field64(2, 0)))
}
