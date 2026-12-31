package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func bhNumber(v int64) *Expr {
	return &Expr{Op: "int", Value: v}
}

func bhField(i, j int) *Expr {
	return &Expr{Op: "col", Table: i, Field: j}
}

func bhBinary(op string, a, b *Expr) *Expr {
	return &Expr{Op: op, L: a, R: b}
}

func bhMatches(a int64, op string, b int64) bool {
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
	panic("unknown relation")
}

func bhValue(rows []Row, expr *Expr) *big.Int {
	switch expr.Op {
	case "int":
		return big.NewInt(expr.Value)
	case "col":
		return big.NewInt(rows[expr.Table][expr.Field])
	}
	left, right := bhValue(rows, expr.L), bhValue(rows, expr.R)
	switch expr.Op {
	case "+":
		return new(big.Int).Add(left, right)
	case "-":
		return new(big.Int).Sub(left, right)
	case "*":
		return new(big.Int).Mul(left, right)
	}
	panic("unknown operation")
}

func bhExhaustive(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	selected := make([]Row, len(tables))
	total := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			total.Add(total, bhValue(selected, expr))
			return
		}
		for _, row := range tables[i] {
			if i > 0 {
				edge := edges[i-1]
				if !bhMatches(selected[edge.Parent][edge.Left], edge.Op, row[edge.Right]) {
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

func bhCheck(t *testing.T, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	expected := bhExhaustive(tables, edges, expr)
	actual := Solve(tables, edges, expr)
	if actual == nil || actual.Cmp(expected) != 0 {
		t.Fatalf("got %v, expected %v for edges %v and rows %v", actual, expected, edges, tables)
	}
}

func bhFormula(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 || r.Intn(5) == 0 {
		if r.Intn(4) == 0 {
			return bhNumber(int64(r.Intn(11) - 5))
		}
		return bhField(r.Intn(n), r.Intn(4))
	}
	left := bhFormula(r, n, depth-1)
	right := left
	if r.Intn(4) != 0 {
		right = bhFormula(r, n, depth-1)
	}
	ops := [...]string{"+", "-", "*"}
	return bhBinary(ops[r.Intn(len(ops))], left, right)
}

func TestBHSmallTrees(t *testing.T) {
	r := rand.New(rand.NewSource(43128))
	relations := [...]string{"==", "!=", "<", ">", "<=", ">=", "*"}
	values := [...]int64{-1000000, -4, -2, -1, 0, 0, 1, 2, 3, 1000000}
	for trial := 0; trial < 420; trial++ {
		n := 1 + r.Intn(8)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		budget := 128
		for i := range tables {
			size := 1 + r.Intn(3)
			if size > budget {
				size = 1
			}
			budget /= size
			tables[i] = make([]Row, size)
			for j := range tables[i] {
				if j > 0 && r.Intn(3) == 0 {
					tables[i][j] = tables[i][j-1]
					continue
				}
				for k := range tables[i][j] {
					tables[i][j][k] = values[r.Intn(len(values))]
				}
			}
			if i > 0 {
				edges[i-1] = Edge{Parent: r.Intn(i), Left: r.Intn(4), Op: relations[r.Intn(len(relations))], Right: r.Intn(4)}
			}
		}
		if trial%19 == 0 {
			tables[r.Intn(n)] = nil
		}
		x, y := bhField(0, 1), bhField(n-1, 2)
		expr := bhFormula(r, n, 3)
		switch trial % 7 {
		case 0:
			expr = bhNumber(-3)
		case 1:
			expr = bhBinary("*", bhBinary("+", x, y), bhBinary("-", x, y))
		case 2:
			expr = bhBinary("-", bhBinary("*", x, y), bhBinary("*", y, x))
		case 3:
			expr = bhBinary("*", bhBinary("*", x, x), bhBinary("+", x, y))
		}
		bhCheck(t, tables, edges, expr)
	}
}

func TestBHEqualBoundaries(t *testing.T) {
	tables := [][]Row{
		{{5, 0, 2, 1}, {-2, 1, 3, 2}, {-2, 1, 3, 2}, {8, -3, 1, 0}},
		{{0, 1, 1, 3}, {4, -2, 1, -5}, {4, -2, 1, -5}, {2, 0, -2, 0}},
		{{2, -4, 3, 1}, {6, 1, -6, 0}, {8, -2, 0, 1}},
	}
	ops := [...]string{"==", "!=", "<", ">", "<=", ">=", "*"}
	x, y, z := bhField(0, 0), bhField(1, 3), bhField(2, 2)
	expr := bhBinary("+", bhBinary("*", bhBinary("-", x, y), z), bhBinary("*", x, y))
	for _, a := range ops {
		for _, b := range ops {
			for parent := 0; parent <= 1; parent++ {
				edges := []Edge{{Parent: 0, Left: 1, Op: a, Right: 2}, {Parent: parent, Left: 2, Op: b, Right: 1}}
				bhCheck(t, tables, edges, expr)
				bhCheck(t, tables, edges, bhNumber(1))
			}
		}
	}
}

func TestBHHugeSelections(t *testing.T) {
	// Each four-table chain chooses one common key, and every row has
	// 512 choices at that key. The two chains are independent.
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = make([]Row, 1024)
		for j := range tables[i] {
			x, y := int64(-3), int64(4)
			if j&2 != 0 {
				x, y = 1, 6
			}
			tables[i][j] = Row{int64(j & 1), x, y, 1000000}
		}
		if i > 0 {
			edges[i-1] = Edge{Parent: i - 1, Left: 0, Op: "==", Right: 0}
		}
	}
	edges[3].Op = "*"
	// Mean within-row product is (-12+6)/2 = -3 for either key.
	p := bhBinary("*", bhField(0, 1), bhField(0, 2))
	expr := bhBinary("*", bhBinary("+", p, bhNumber(1)), bhField(7, 3))
	want := new(big.Int).Lsh(big.NewInt(-2000000), 74)
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("large selection sum got %v, want %v", got, want)
	}
}

func TestBHOverflowAndCancellation(t *testing.T) {
	tables := [][]Row{{{1000000, 1, 0, 0}, {-1000000, 1, 0, 0}}}
	x := bhField(0, 0)
	c := bhNumber(1000000)
	square := bhBinary("*", x, x)
	fourth := bhBinary("*", square, square)
	k := bhBinary("*", c, c)
	bigConstant := bhBinary("*", k, k)
	bhCheck(t, tables, nil, fourth)
	almost := bhBinary("-", bhBinary("+", fourth, bhNumber(7)), bigConstant)
	got := Solve(tables, nil, almost)
	if got == nil || got.Cmp(big.NewInt(14)) != 0 {
		t.Fatalf("large cancelling products left %v", got)
	}
	got.SetInt64(0)
	bhCheck(t, tables, nil, almost)
	bhCheck(t, tables, nil, bhBinary("*", fourth, bhBinary("*", x, x)))
}

func TestBHFactorLimits(t *testing.T) {
	tables := [][]Row{
		{{-1, 1000000, 2, 0}, {0, 999999, -2, 0}, {1, -1000000, 2, 1}},
		{{-1, 999999, 1, 1}, {0, -1000000, 2, 3}, {1, 1000000, 1, 2}, {1, 1000000, 1, 2}},
	}
	x, y := bhField(0, 1), bhField(1, 1)
	// Six binomials give 64 terms before collecting repeated monomials.
	difference := bhBinary("-", x, y)
	sixth := difference
	for i := 1; i < 6; i++ {
		sixth = bhBinary("*", sixth, difference)
	}
	// Two 24-leaf products and their multiplication give 95 tree nodes.
	high := x
	for i := 1; i < 24; i++ {
		high = bhBinary("*", high, x)
	}
	bhCheck(t, tables[:1], nil, bhBinary("*", high, high))
	cube := bhBinary("*", bhBinary("*", y, y), y)
	signed := bhBinary("-", bhBinary("*", x, cube), bhBinary("*", x, y))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}
		bhCheck(t, tables, edges, sixth)
		bhCheck(t, tables, edges, signed)
	}
}

func TestBHLeafBound(t *testing.T) {
	rows := make([]Row, 16384)
	for i := range rows {
		rows[i] = Row{1000000, -1000000, 0, 0}
	}
	expr := bhBinary("*", bhField(0, 0), bhField(0, 1))
	want := big.NewInt(-16384 * 1000000 * 1000000)
	got := Solve([][]Row{rows}, nil, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("leaf sum got %v, want %v", got, want)
	}
}
