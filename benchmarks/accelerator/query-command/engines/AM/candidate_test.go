package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func amLit(v int64) *Expr              { return &Expr{Op: "int", Value: v} }
func amCol(t, f int) *Expr             { return &Expr{Op: "col", Table: t, Field: f} }
func amOp(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

func amAccept(a int64, op string, b int64) bool {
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

// Interpret the original expression at complete physical row tuples.
// No grouping, sorting, polynomial expansion or algebraic shortcuts.
func amOracle(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	selected := make([]Row, len(tables))
	result := new(big.Int)
	var evaluate func(*Expr) *big.Int
	evaluate = func(e *Expr) *big.Int {
		switch e.Op {
		case "int":
			return big.NewInt(e.Value)
		case "col":
			return big.NewInt(selected[e.Table][e.Field])
		}
		a, b := evaluate(e.L), evaluate(e.R)
		switch e.Op {
		case "+":
			return a.Add(a, b)
		case "-":
			return a.Sub(a, b)
		case "*":
			return a.Mul(a, b)
		}
		panic("invalid expression")
	}
	var walk func(int)
	walk = func(i int) {
		if i == len(tables) {
			result.Add(result, evaluate(expr))
			return
		}
		for _, row := range tables[i] {
			if i > 0 {
				e := edges[i-1]
				if !amAccept(selected[e.Parent][e.Left], e.Op, row[e.Right]) {
					continue
				}
			}
			selected[i] = row
			walk(i + 1)
		}
	}
	walk(0)
	return result
}

func amCompare(t *testing.T, label int, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	expected := amOracle(tables, edges, expr)
	actual := Solve(tables, edges, expr)
	if actual == nil || actual.Cmp(expected) != 0 {
		t.Fatalf("case %d gave %v, expected %v, edges %v, tables %v", label, actual, expected, edges, tables)
	}
}

func amRandomExpression(r *rand.Rand, d, levels int) *Expr {
	if levels == 0 || r.Intn(6) == 0 {
		if r.Intn(4) == 0 {
			return amLit(int64(r.Intn(11) - 5))
		}
		return amCol(r.Intn(d), r.Intn(4))
	}
	ops := [...]string{"+", "-", "*"}
	return amOp(ops[r.Intn(len(ops))], amRandomExpression(r, d, levels-1), amRandomExpression(r, d, levels-1))
}

func TestAMRandom(t *testing.T) {
	r := rand.New(rand.NewSource(3749361))
	ops := [...]string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 480; trial++ {
		d := 1 + r.Intn(8)
		tables := make([][]Row, d)
		edges := make([]Edge, d-1)
		for i := range tables {
			rows := make([]Row, 1+r.Intn(3))
			for j := range rows {
				for f := range rows[j] {
					x := int64(r.Intn(9) - 4)
					if trial%3 == 0 {
						x *= 200000
					}
					rows[j][f] = x
				}
			}
			if len(rows) > 1 && r.Intn(3) == 0 {
				rows[1] = rows[0]
			}
			tables[i] = rows
			if i > 0 {
				edges[i-1] = Edge{Parent: r.Intn(i), Left: r.Intn(4), Op: ops[r.Intn(len(ops))], Right: r.Intn(4)}
			}
		}
		if trial%19 == 0 {
			tables[r.Intn(d)] = nil
		}
		value := amRandomExpression(r, d, 3)
		a := amCol(r.Intn(d), r.Intn(4))
		switch trial % 7 {
		case 0:
			value = amOp("+", value, amOp("*", a, a))
		case 1:
			value = amOp("-", amOp("+", value, a), a)
		case 2:
			value = amLit(-3)
		case 3:
			value = amOp("*", value, amOp("-", a, amLit(-1)))
		case 4:
			value = amOp("-", value, value)
		case 5:
			value = amLit(0)
		}
		amCompare(t, trial, tables, edges, value)
	}
}

func TestAMThresholds(t *testing.T) {
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for _, scale := range []int64{1, 100000} {
		var parent, child []Row
		for i := int64(-5); i <= 5; i++ {
			parent = append(parent, Row{2 - i, scale * i, i + 1, -i})
		}
		for _, k := range []int64{-3, -3, -1, 0, 2, 2, 3} {
			child = append(child, Row{k - 2, 1 - k, scale * k, 3 + k})
		}
		tables := [][]Row{parent, child}
		x, y := amCol(0, 0), amCol(1, 1)
		value := amOp("*", amOp("-", amOp("*", x, x), y), amOp("+", x, y))
		for i, operator := range ops {
			edges := []Edge{{Parent: 0, Left: 1, Op: operator, Right: 2}}
			amCompare(t, i, tables, edges, value)
			amCompare(t, i, tables, edges, amLit(1))
			amCompare(t, i, tables, edges, amOp("*", amOp("*", y, y), x))
		}
	}
}

func amPower(x *Expr, n int) *Expr {
	if n == 1 {
		return x
	}
	return amOp("*", amPower(x, n/2), amPower(x, n-n/2))
}

func TestAMExactArithmetic(t *testing.T) {
	a, b := amCol(0, 0), amCol(0, 1)
	rows := []Row{{1000000, -1000000, 13, -7}}
	cancellation := amOp("+", amOp("-", amPower(a, 4), amPower(b, 4)), amCol(0, 2))
	amCompare(t, 1, [][]Row{rows}, nil, cancellation)
	amCompare(t, 2, [][]Row{rows}, nil, amOp("*", amPower(amLit(-1000000), 9), b))
	amCompare(t, 3, [][]Row{rows}, nil, amOp("-", amPower(a, 7), amPower(a, 7)))
	amCompare(t, 4, [][]Row{rows, rows}, []Edge{{Parent: 0, Left: 0, Op: "<", Right: 0}}, amPower(a, 8))

	// Alternating small and wide terms share a descendant on both paths.
	shared := []Row{{1, 1000000, 1, 3}, {2, -900000, 2, 4}, {3, 700000, 1, -6}, {1, 1000000, 1, 3}}
	tables := [][]Row{shared, shared, shared}
	leaf := amCol(2, 3)
	narrowA := amOp("*", amCol(0, 3), leaf)
	wideA := amOp("*", amPower(amCol(1, 1), 5), leaf)
	narrowB := amOp("*", amCol(1, 3), leaf)
	wideB := amOp("*", amPower(amCol(0, 1), 6), leaf)
	mixed := amOp("-", amOp("+", narrowA, wideA), amOp("+", narrowB, wideB))
	for i, op := range []string{"!=", "==", ">=", ">", "<", "<=", "*"} {
		edges := []Edge{
			{Parent: 0, Left: 0, Op: op, Right: 0},
			{Parent: 1, Left: 2, Op: "<=", Right: 0},
		}
		amCompare(t, i, tables, edges, mixed)
	}

	// All terms below use the maximum permitted distribution of 64 products.
	product := amOp("+", a, b)
	for i := 1; i < 6; i++ {
		product = amOp("*", product, amOp("+", a, b))
	}
	amCompare(t, 5, [][]Row{shared}, nil, product)
}

func TestAMHugeProduct(t *testing.T) {
	// All 256^8 physical tuples match. This test never enumerates them.
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = make([]Row, 256)
		for j := range tables[i] {
			tables[i][j] = Row{7, 1000000, -999999, 0}
		}
		if i > 0 {
			edges[i-1] = Edge{Parent: (i - 1) / 2, Left: 0, Op: "==", Right: 0}
		}
	}
	count := new(big.Int).Lsh(big.NewInt(1), 64)
	got := Solve(tables, edges, amLit(1))
	if got == nil || got.Cmp(count) != 0 {
		t.Fatalf("multiplicity %v, expected %v", got, count)
	}
	got.SetInt64(-1)
	// The balanced power plus the leading factor uses exactly 95 nodes.
	expr := amOp("*", amCol(0, 2), amPower(amCol(7, 1), 47))
	expected := new(big.Int).Exp(big.NewInt(1000000), big.NewInt(47), nil)
	expected.Mul(expected, big.NewInt(-999999))
	expected.Mul(expected, count)
	actual := Solve(tables, edges, expr)
	if actual == nil || actual.Cmp(expected) != 0 || got.Int64() != -1 {
		t.Fatalf("large sum %v, expected %v", actual, expected)
	}
}

func TestAMFanoutBound(t *testing.T) {
	// Eight matches can each contribute 10^18 in signed arithmetic.
	// Ten require a wider sum even though each product still fits.
	x, y := amCol(0, 1), amCol(1, 1)
	cube := amOp("*", x, amOp("*", y, y))
	for _, n := range []int{8, 10} {
		rows := make([]Row, n)
		for i := range rows {
			rows[i] = Row{int64(i), -1000000, 0, 0}
		}
		amCompare(t, n, [][]Row{rows, rows}, []Edge{{Parent: 0, Op: "=="}}, cube)
	}

	// The same physical rows are bound independently in all eight tables.
	rows := make([]Row, 256)
	for i := range rows {
		rows[i] = Row{int64(i), int64(i) - 128, 1, 0}
	}
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = rows
		if i > 0 {
			edges[i-1] = Edge{Parent: (i - 1) / 2, Op: "=="}
		}
	}
	value := Solve(tables, edges, amCol(7, 1))
	if value == nil || value.Cmp(big.NewInt(-128)) != 0 {
		t.Fatalf("unique keys gave %v", value)
	}
	for i := range edges {
		edges[i].Op = "*"
	}
	actual := Solve(tables, edges, amLit(1))
	expected := new(big.Int).Lsh(big.NewInt(1), 64)
	if actual == nil || actual.Cmp(expected) != 0 {
		t.Fatalf("independent tables gave %v, expected %v", actual, expected)
	}
}

func TestAMBindingIsolation(t *testing.T) {
	data := [...]Row{
		{1000000, 2, -3, 0},
		{-1000000, 5, 6, 7},
		{0, -2, 8, 0},
		{-1000000, 5, 6, 7},
	}
	original := data
	tables := [][]Row{data[:], data[1:], data[:3]}
	shared := amCol(0, 1)
	square := amOp("*", shared, shared)
	value := amOp("-", amOp("*", square, amCol(1, 2)), amOp("*", shared, amCol(2, 3)))
	savedLeaf, savedSquare, savedRoot := *shared, *square, *value
	for i, op := range []string{"<", "<=", ">", ">=", "!=", "==", "*"} {
		edges := [...]Edge{{Parent: 0, Op: op}, {Parent: 0, Op: "!="}}
		before := edges
		amCompare(t, i, tables, edges[:], value)
		if original != data || before != edges || *shared != savedLeaf || *square != savedSquare || *value != savedRoot {
			t.Fatal("query changed shared input")
		}
	}
	deep := amCol(0, 3)
	for i := 0; i < 31; i++ {
		deep = amOp("-", amLit(-1000000), deep)
	}
	amCompare(t, 31, tables[:1], nil, deep)
}
