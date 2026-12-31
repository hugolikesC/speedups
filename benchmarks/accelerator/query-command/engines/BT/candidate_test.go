package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func narrowLiteral(v int64) *Expr              { return &Expr{Op: "int", Value: v} }
func narrowField(i, j int) *Expr               { return &Expr{Op: "col", Table: i, Field: j} }
func narrowBinary(op string, x, y *Expr) *Expr { return &Expr{Op: op, L: x, R: y} }
func narrowPower(x *Expr, n int) *Expr {
	out := x
	for i := 1; i < n; i++ {
		out = narrowBinary("*", out, x)
	}
	return out
}

func narrowRefValue(x *Expr, selection []Row) *big.Int {
	switch x.Op {
	case "int":
		return big.NewInt(x.Value)
	case "col":
		return big.NewInt(selection[x.Table][x.Field])
	}
	left, right := narrowRefValue(x.L, selection), narrowRefValue(x.R, selection)
	switch x.Op {
	case "+":
		return left.Add(left, right)
	case "-":
		return left.Sub(left, right)
	case "*":
		return left.Mul(left, right)
	}
	panic("unknown expression")
}

func narrowAccept(a int64, op string, b int64) bool {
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
	panic("unknown comparison")
}

func narrowRef(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	selection := make([]Row, len(tables))
	answer := new(big.Int)
	var pick func(int)
	pick = func(i int) {
		if i == len(tables) {
			answer.Add(answer, narrowRefValue(expr, selection))
			return
		}
		for _, row := range tables[i] {
			if i != 0 {
				e := edges[i-1]
				if !narrowAccept(selection[e.Parent][e.Left], e.Op, row[e.Right]) {
					continue
				}
			}
			selection[i] = row
			pick(i + 1)
		}
	}
	pick(0)
	return answer
}

// All small examples in this suite must succeed whenever the answer fits.
func narrowCompare(t *testing.T, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := narrowRef(tables, edges, expr)
	got, ok := Try(tables, edges, expr)
	if ok != want.IsInt64() || (ok && got != want.Int64()) || (!ok && got != 0) {
		t.Fatalf("got (%d,%t), want %s on %v with %v", got, ok, want, tables, edges)
	}
}

func narrowRandomExpr(rng *rand.Rand, n, depth int) *Expr {
	if depth == 0 || rng.Intn(5) == 0 {
		if rng.Intn(4) == 0 {
			return narrowLiteral(int64(rng.Intn(7) - 3))
		}
		return narrowField(rng.Intn(n), rng.Intn(4))
	}
	ops := [...]string{"+", "-", "*", "*"}
	left := narrowRandomExpr(rng, n, depth-1)
	right := narrowRandomExpr(rng, n, depth-1)
	if rng.Intn(6) == 0 {
		right = left
	}
	return narrowBinary(ops[rng.Intn(len(ops))], left, right)
}

func TestNarrowRandom(t *testing.T) {
	rng := rand.New(rand.NewSource(71157))
	ops := [...]string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 420; trial++ {
		n := 1 + rng.Intn(6)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			rows := make([]Row, 1+rng.Intn(3))
			for j := range rows {
				for k := range rows[j] {
					rows[j][k] = int64(rng.Intn(7) - 3)
				}
				if j > 0 && rng.Intn(4) == 0 {
					rows[j] = rows[j-1]
				}
			}
			tables[i] = rows
			if i != 0 {
				edges[i-1] = Edge{Parent: rng.Intn(i), Left: rng.Intn(4), Op: ops[(trial+i)%len(ops)], Right: rng.Intn(4)}
			}
		}
		if trial%17 == 0 {
			tables[rng.Intn(n)] = nil
		}
		expr := narrowRandomExpr(rng, n, 3)
		if trial%9 == 0 {
			col := narrowField(n-1, 1)
			expr = narrowBinary("-", narrowPower(col, 2), narrowBinary("*", col, narrowLiteral(3)))
		} else if trial%13 == 0 {
			expr = narrowBinary("-", expr, expr)
		}
		narrowCompare(t, tables, edges, expr)
	}
}

func TestNarrowLayouts(t *testing.T) {
	a := []Row{{-2, 3, -2, 1}, {0, -3, 1, 1}, {0, -3, 1, 1}, {1, 2, 5, 2}}
	b := []Row{{-2, 1, 4, 2}, {1, -1, 7, 3}, {1, 2, 1, 2}, {4, -1, -2, 5}}
	c := []Row{{1, 2, -3, 1}, {3, 1, 0, -1}, {3, 1, 0, -1}}
	x, y, z := narrowField(0, 1), narrowField(1, 1), narrowField(2, 1)
	dense := narrowPower(narrowBinary("+", x, y), 6)
	mixed := narrowBinary("+", narrowBinary("*", x, y), narrowBinary("-", z, narrowBinary("*", x, z)))
	cancel := narrowBinary("-", narrowBinary("*", x, y), narrowBinary("*", y, x))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		for _, parent := range []int{0, 1} {
			edges := []Edge{{Parent: 0, Left: 2, Op: op, Right: 0}, {Parent: parent, Left: 3, Op: "!=", Right: 0}}
			for _, expr := range []*Expr{narrowLiteral(-3), dense, mixed, cancel} {
				narrowCompare(t, [][]Row{a, b, c}, edges, expr)
				narrowCompare(t, [][]Row{b, a, c}, edges, expr)
			}
		}
	}
	// The sole parent key rules out every child.
	narrowCompare(t, [][]Row{{{2}, {2}}, {{2}, {2}}}, []Edge{{Op: "!="}}, narrowLiteral(5))
	// The complete group sum cancels, but one exclusion leaves a contribution.
	narrowCompare(t, [][]Row{{{1}, {4}}, {{1, 5}, {2, -5}}}, []Edge{{Op: "!="}}, y)
}

func TestNarrowArithmetic(t *testing.T) {
	const low int64 = -1 << 63
	const high int64 = 1<<63 - 1
	values := []int64{low, low + 1, -3037000500, -2147483648, -2, -1, 0, 1, 2, 2147483648, 3037000499, 3037000500, high - 1, high}
	for _, a := range values {
		for _, b := range values {
			x, y := big.NewInt(a), big.NewInt(b)
			check := func(op string, want *big.Int, got int64, ok bool) {
				t.Helper()
				if ok != want.IsInt64() || (ok && got != want.Int64()) {
					t.Fatalf("%d %s %d gave (%d,%t), want %s", a, op, b, got, ok, want)
				}
			}
			v, ok := narrowAdd(a, b)
			check("+", new(big.Int).Add(x, y), v, ok)
			v, ok = narrowSub(a, b)
			check("-", new(big.Int).Sub(x, y), v, ok)
			v, ok = narrowMul(a, b)
			check("*", new(big.Int).Mul(x, y), v, ok)
		}
	}
}

func TestNarrowBoundaries(t *testing.T) {
	one := [][]Row{{{1}}}
	minimum := narrowPower(narrowLiteral(-512), 7)
	narrowCompare(t, one, nil, minimum)
	narrowCompare(t, one, nil, narrowBinary("-", minimum, narrowLiteral(-1)))
	narrowCompare(t, one, nil, narrowBinary("-", narrowLiteral(0), minimum))
	narrowCompare(t, one, nil, narrowBinary("*", minimum, narrowLiteral(-1)))
	narrowCompare(t, one, nil, narrowBinary("+", minimum, narrowLiteral(-1)))
	narrowCompare(t, one, nil, narrowBinary("*", minimum, narrowLiteral(0)))
	column := narrowField(0, 0)
	narrowCompare(t, [][]Row{{{1000000}}}, nil, narrowPower(column, 4))
	narrowCompare(t, [][]Row{{{1000000, 0}}}, nil, narrowBinary("*", narrowPower(column, 4), narrowField(0, 1)))

	// Each child magnitude is 512^6 times 256, or 2^62.
	weight := narrowBinary("*", narrowPower(narrowField(1, 1), 6), narrowField(1, 2))
	expr := narrowBinary("*", narrowField(0, 1), weight)
	// Total overflows. Both separate exclusions fit, then cancel at the root.
	pairs := [][]Row{{{1, 1}, {2, -1}}, {{1, 512, 256}, {2, 512, 256}}}
	narrowCompare(t, pairs, []Edge{{Op: "!="}}, expr)
	// Total fits. Subtracting the negative bucket overflows.
	three := [][]Row{{{1, 1}, {2, 0}, {3, 0}}, {{1, 512, -256}, {2, 512, 256}, {3, 512, 256}}}
	narrowCompare(t, three, []Edge{{Op: "!="}}, expr)
	// A cumulative comparison overflows only at the second threshold.
	prefix := [][]Row{{{1, 1}, {2, 1}}, {{1, 512, 256}, {2, 512, 256}}}
	narrowCompare(t, prefix, []Edge{{Op: ">="}}, expr)
}

func TestNarrowHugeProducts(t *testing.T) {
	// Seven tables of 512 identical rows have 2^63 physical selections.
	// Their negative count is representable. Their positive count is not.
	tables := make([][]Row, 7)
	edges := make([]Edge, 6)
	for i := range tables {
		tables[i] = make([]Row, 512)
		for j := range tables[i] {
			tables[i][j] = Row{5, -1, 2, 3}
		}
		if i != 0 {
			edges[i-1] = Edge{Parent: (i - 1) / 2, Op: "*"}
		}
	}
	got, ok := Try(tables[:6], edges[:5], narrowLiteral(3))
	if !ok || got != 3*(int64(1)<<54) {
		t.Fatalf("six tables gave (%d,%t)", got, ok)
	}
	got, ok = Try(tables, edges, narrowField(0, 1))
	if !ok || got != -1<<63 {
		t.Fatalf("signed minimum gave (%d,%t)", got, ok)
	}
	got, ok = Try(tables, edges, narrowLiteral(1))
	if ok || got != 0 {
		t.Fatalf("positive overflow gave (%d,%t)", got, ok)
	}
	got, ok = Try(tables, edges, narrowLiteral(-1))
	if !ok || got != -1<<63 {
		t.Fatalf("negative product gave (%d,%t)", got, ok)
	}
	for i := range edges {
		edges[i].Op = "=="
	}
	got, ok = Try(tables, edges, narrowField(0, 1))
	if !ok || got != -1<<63 {
		t.Fatalf("duplicate keys gave (%d,%t)", got, ok)
	}
	// The difference vanishes on every selection even though the count
	// of 512^8 physical choices would overflow.
	tables = append(tables, tables[0])
	edges = append(edges, Edge{Parent: 6, Op: "=="})
	same := narrowBinary("-", narrowField(7, 0), narrowField(0, 0))
	got, ok = Try(tables, edges, same)
	if !ok || got != 0 {
		t.Fatalf("equal-key cancellation gave (%d,%t)", got, ok)
	}
}
