package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func dInt(n int64) *Expr                     { return &Expr{Op: "int", Value: n} }
func dCol(i, j int) *Expr                    { return &Expr{Op: "col", Table: i, Field: j} }
func dOp(op string, left, right *Expr) *Expr { return &Expr{Op: op, L: left, R: right} }

func dPower(x *Expr, p int) *Expr {
	if p == 1 {
		return x
	}
	return dOp("*", dPower(x, p/2), dPower(x, p-p/2))
}

// Evaluate the syntax tree at an actual selection, without distributing.
func dEvaluate(e *Expr, selected []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(selected[e.Table][e.Field])
	}
	a, b := dEvaluate(e.L, selected), dEvaluate(e.R, selected)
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

func dCompare(x, y int64, op string) bool {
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
	case "*":
		return true
	}
	panic("unknown edge")
}

func dBrute(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	selected := make([]Row, len(tables))
	answer := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			answer.Add(answer, dEvaluate(expr, selected))
			return
		}
		for _, row := range tables[i] {
			if i > 0 {
				e := edges[i-1]
				if !dCompare(selected[e.Parent][e.Left], row[e.Right], e.Op) {
					continue
				}
			}
			selected[i] = row
			visit(i + 1)
		}
	}
	visit(0)
	return answer
}

func dCheck(t *testing.T, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := dBrute(tables, edges, expr)
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("got %v, want %v, tables %v, edges %v", got, want, tables, edges)
	}
}

func dRandomExpr(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 || r.Intn(6) == 0 {
		if r.Intn(4) == 0 {
			return dInt(r.Int63n(19) - 9)
		}
		return dCol(r.Intn(n), r.Intn(4))
	}
	op := []string{"+", "-", "*", "*"}[r.Intn(4)]
	return dOp(op, dRandomExpr(r, n, depth-1), dRandomExpr(r, n, depth-1))
}

func TestExactRandom(t *testing.T) {
	r := rand.New(rand.NewSource(38147))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 420; trial++ {
		n := 1 + r.Intn(8)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			size := 1 + r.Intn(3)
			if n > 5 {
				size = 1 + r.Intn(2)
			}
			if trial%13 == 0 {
				size = 1
			}
			tables[i] = make([]Row, size)
			for j := range tables[i] {
				for k := range tables[i][j] {
					tables[i][j][k] = r.Int63n(11) - 5
				}
			}
			if i > 0 {
				e := Edge{Parent: r.Intn(i), Left: r.Intn(4), Right: r.Intn(4), Op: ops[(trial+i)%len(ops)]}
				edges[i-1] = e
				// In half the runs, guarantee a witness before possibly
				// emptying a table, so selective joins exercise arithmetic.
				if trial%2 == 1 {
					v := tables[e.Parent][0][e.Left]
					switch e.Op {
					case "<", "!=":
						v++
					case ">":
						v--
					}
					tables[i][0][e.Right] = v
				}
			}
			if size > 1 && (trial+i)%4 == 0 {
				tables[i][1] = tables[i][0]
			}
		}
		if trial%23 == 0 {
			tables[r.Intn(n)] = nil
		}
		expr := dRandomExpr(r, n, 3)
		x, y := dCol(r.Intn(n), r.Intn(4)), dCol(r.Intn(n), r.Intn(4))
		switch trial % 10 {
		case 0:
			expr = dInt(-3)
		case 1:
			expr = dOp("*", x, dOp("*", x, y))
		case 2:
			expr = dOp("-", dOp("*", x, y), dOp("*", y, x))
		case 3:
			expr = dOp("+", dOp("*", x, y), dInt(1))
		}
		dCheck(t, tables, edges, expr)
	}
}

func TestExactTiesAndMissing(t *testing.T) {
	parent := []Row{{0, 3}, {-2, 9}, {1, -8}, {3, 5}, {-5, 1}, {0, 3}}
	child := []Row{{0, 0, 1, -6}, {0, 0, -2, 1}, {0, 0, 1, -6}, {0, 0, 0, 7}, {0, 0, 0, -7}}
	weighted := dOp("+", dOp("*", dCol(0, 1), dCol(1, 3)), dInt(11))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 2}}
		dCheck(t, [][]Row{parent, child}, edges, weighted)
		dCheck(t, [][]Row{parent, child}, edges, dInt(1))
		dCheck(t, [][]Row{parent, child[:1]}, edges, weighted)
		dCheck(t, [][]Row{nil, child}, edges, weighted)
	}
	// Both edges separately admit pairs, but their parent supports are disjoint.
	dCheck(t, [][]Row{{{0}, {1}}, {{0}, {0}}, {{1}, {1}}},
		[]Edge{{Parent: 0, Op: "=="}, {Parent: 0, Op: "=="}}, dInt(1))
}

func TestExactAllTerms(t *testing.T) {
	tables := make([][]Row, 6)
	var expr *Expr
	for i := range tables {
		tables[i] = []Row{{-1, 2, 4, -1}, {1, -3, 5, 4}}
		binomial := dOp("+", dCol(i, 1), dCol((i+1)%6, 2))
		if i == 0 {
			expr = binomial
		} else {
			expr = dOp("*", expr, binomial)
		}
	}
	edges := []Edge{{Parent: 0, Op: "<="}, {Parent: 0, Op: "!="}, {Parent: 1, Op: "=="},
		{Parent: 2, Op: ">="}, {Parent: 1, Op: "<"}}
	dCheck(t, tables, edges, expr)
	edges[1].Op = "*"
	dCheck(t, tables, edges, expr)
}

func TestExactOverflow(t *testing.T) {
	rows := [][]Row{{{-1000000}, {1000000}, {0}}}
	x := dCol(0, 0)
	// The balanced product uses all 95 allowed nodes.
	pow := dPower(x, 48)
	dCheck(t, rows, nil, pow)
	v := Solve(rows, nil, pow)
	v.SetInt64(1)
	dCheck(t, rows, nil, pow)
	// (-8)^21 is the signed 64-bit minimum. Exercise both negation and
	// accumulation across the signed endpoints.
	p := dPower(x, 21)
	dCheck(t, [][]Row{{{-8}, {0}}}, nil, dOp("-", dInt(0), p))
	dCheck(t, [][]Row{{{-8}, {-1}, {8}}}, nil, p)
	dCheck(t, [][]Row{{{8}, {-8}, {1}}}, nil, p)
	huge := dPower(dInt(1000000), 4)
	expr := dOp("+", dOp("-", dOp("*", huge, x), dOp("*", huge, dCol(0, 1))), dInt(1))
	dCheck(t, [][]Row{{{9, -3}, {-4, 8}}}, nil, expr)
	// Signed prefix sums and the complement of a key must remain exact.
	for _, op := range []string{"<", ">=", "!="} {
		dCheck(t, [][]Row{{{-2}, {0}, {1}, {3}}, {{-1, 8}, {0, -8}, {0, -1}, {1, 8}}},
			[]Edge{{Parent: 0, Op: op}}, dPower(dCol(1, 1), 21))
	}
	// Total one minus a bucket at the signed minimum must promote.
	dCheck(t, [][]Row{{{0}, {2}}, {{0, -8}, {1, 8}, {2, 1}}},
		[]Edge{{Parent: 0, Op: "!="}}, dPower(dCol(1, 1), 21))
}

func TestExactLargeProduct(t *testing.T) {
	const n = 512
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	expr := dCol(0, 1)
	for i := range tables {
		sign := int64(1000000)
		if i == 0 {
			sign = -sign
		}
		tables[i] = make([]Row, n)
		for j := range tables[i] {
			tables[i][j] = Row{int64(j % 2), sign, 0, 3}
		}
		if i > 0 {
			edges[i-1] = Edge{Parent: (i - 1) / 2, Op: "=="}
			expr = dOp("*", expr, dCol(i, 1))
		}
	}
	// All eight rows share one of two keys. Each key leaves n/2 choices
	// per table. Only the first table contributes a negative factor.
	count := Solve(tables, edges, dInt(1))
	if count == nil || count.Cmp(new(big.Int).Lsh(big.NewInt(1), 65)) != 0 {
		t.Fatalf("connected count got %v, want 2^65", count)
	}
	want := big.NewInt(-2)
	for i := 0; i < 8; i++ {
		want.Mul(want, big.NewInt(n/2*1000000))
	}
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("connected product got %v, want %v", got, want)
	}
	for i := range edges {
		edges[i].Op = "*"
	}
	want.SetInt64(-1)
	for i := 0; i < 8; i++ {
		want.Mul(want, big.NewInt(n*1000000))
	}
	got = Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("independent product got %v, want %v", got, want)
	}
}
