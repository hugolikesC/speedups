package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func literal(v int64) *Expr              { return &Expr{Op: "int", Value: v} }
func field(t, f int) *Expr               { return &Expr{Op: "col", Table: t, Field: f} }
func binary(op string, l, r *Expr) *Expr { return &Expr{Op: op, L: l, R: r} }

// Deliberately evaluate the original expression once per full assignment.
func brute(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	selected := make([]Row, len(tables))
	var value func(*Expr) *big.Int
	value = func(x *Expr) *big.Int {
		switch x.Op {
		case "int":
			return big.NewInt(x.Value)
		case "col":
			return big.NewInt(selected[x.Table][x.Field])
		}
		a, b := value(x.L), value(x.R)
		switch x.Op {
		case "+":
			return a.Add(a, b)
		case "-":
			return a.Sub(a, b)
		default:
			return a.Mul(a, b)
		}
	}
	sum := new(big.Int)
	var visit func(int)
	visit = func(t int) {
		if t == len(tables) {
			sum.Add(sum, value(expr))
			return
		}
		for _, r := range tables[t] {
			if t != 0 {
				e := edges[t-1]
				a, b := selected[e.Parent][e.Left], r[e.Right]
				pass := e.Op == "*" || e.Op == "==" && a == b ||
					e.Op == "!=" && a != b || e.Op == "<" && a < b ||
					e.Op == "<=" && a <= b || e.Op == ">" && a > b ||
					e.Op == ">=" && a >= b
				if !pass {
					continue
				}
			}
			selected[t] = r
			visit(t + 1)
		}
	}
	visit(0)
	return sum
}

func compareSmall(t *testing.T, tables [][]Row, edges []Edge, x *Expr) {
	t.Helper()
	want := brute(tables, edges, x)
	got, ok := Try(tables, edges, x)
	if !want.IsInt64() || !ok || got != want.Int64() {
		t.Fatalf("tables %v edges %v got (%d, %t) want %v", tables, edges, got, ok, want)
	}
}

func TestSignedTrees(t *testing.T) {
	rng := rand.New(rand.NewSource(7809))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	arithmetic := []string{"+", "-", "*"}
	for trial := 0; trial < 420; trial++ {
		n := 1 + rng.Intn(5)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for j := range tables {
			rows := make([]Row, 1+rng.Intn(3))
			for i := range rows {
				for f := range rows[i] {
					rows[i][f] = int64(rng.Intn(7) - 3)
				}
				if i > 0 && rng.Intn(3) == 0 {
					rows[i] = rows[0]
				}
			}
			tables[j] = rows
			if j > 0 {
				edges[j-1] = Edge{Parent: rng.Intn(j), Left: rng.Intn(4), Op: ops[(trial+j)%len(ops)], Right: rng.Intn(4)}
			}
		}
		if trial%13 == 0 {
			tables[rng.Intn(n)] = nil
		}
		var formula func(int) *Expr
		formula = func(depth int) *Expr {
			if depth == 0 || rng.Intn(5) == 0 {
				if rng.Intn(4) == 0 {
					return literal(int64(rng.Intn(7) - 3))
				}
				return field(rng.Intn(n), rng.Intn(4))
			}
			return binary(arithmetic[rng.Intn(3)], formula(depth-1), formula(depth-1))
		}
		x := formula(3)
		v := field(n-1, 2)
		switch trial % 6 {
		case 0:
			x = binary("*", x, binary("*", v, v))
		case 1:
			x = binary("-", binary("+", x, v), x)
		case 2:
			x = literal(-3)
		}
		compareSmall(t, tables, edges, x)
	}
}

func TestThresholdsAndProducts(t *testing.T) {
	rows := []Row{{-1000000, 2}, {-1, -3}, {0, 4}, {0, 4}, {1, -2}, {1000000, 3}}
	x := binary("-", binary("*", field(0, 1), field(1, 1)), field(0, 1))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		for _, parent := range [][]Row{rows, rows[2:4], rows[:1], nil} {
			for _, child := range [][]Row{rows, rows[1:2], nil} {
				compareSmall(t, [][]Row{parent, child}, []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}, x)
			}
		}
	}
	// Six binomials expand to 64 products. Different terms revisit the
	// same subtrees, both with and without projected fields.
	tables := [][]Row{rows[1:4], rows[2:5], rows[1:5], rows[1:4]}
	edges := []Edge{{Parent: 0, Left: 0, Op: "<=", Right: 0}, {Parent: 0, Left: 0, Op: "!=", Right: 0}, {Parent: 1, Left: 1, Op: "*", Right: 1}}
	expr := literal(1)
	for i := 0; i < 6; i++ {
		expr = binary("*", expr, binary("-", field(i%4, 1), field((i+1)%4, 0)))
	}
	compareSmall(t, tables, edges, expr)
}

func TestCheckedOperators(t *testing.T) {
	values := []int64{-1 << 63, -1<<63 + 1, -3037000500, -1 << 31, -2, -1, 0, 1, 2,
		1<<31 - 1, 3037000499, 3037000500, 1<<63 - 2, 1<<63 - 1}
	for _, a := range values {
		for _, b := range values {
			left, right := big.NewInt(a), big.NewInt(b)
			wants := []*big.Int{new(big.Int).Add(left, right), new(big.Int).Sub(left, right), new(big.Int).Mul(left, right)}
			for i, fn := range []func(int64, int64) (int64, bool){add, subtract, multiply} {
				v, ok := fn(a, b)
				if ok != wants[i].IsInt64() || ok && v != wants[i].Int64() {
					t.Fatalf("operation %d on %d and %d gave (%d,%t) want %v", i, a, b, v, ok, wants[i])
				}
			}
		}
	}
}

func TestFanoutAndSignedLimit(t *testing.T) {
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = make([]Row, 128)
		if i > 0 {
			edges[i-1] = Edge{Parent: (i - 1) / 2, Left: 0, Op: "==", Right: 0}
		}
	}
	for i := range tables[0] {
		tables[0][i][1] = -128
	}
	// 128^8 matching assignments, each worth 1 or -128 respectively.
	if v, ok := Try(tables, edges, literal(1)); !ok || v != 1<<56 {
		t.Fatalf("fanout got (%d,%t)", v, ok)
	}
	x := field(0, 1)
	if v, ok := Try(tables, edges, x); !ok || v != -1<<63 {
		t.Fatalf("signed minimum got (%d,%t)", v, ok)
	}
	for _, expr := range []*Expr{literal(128), binary("-", literal(0), x), binary("*", x, literal(-1))} {
		if v, ok := Try(tables, edges, expr); ok || v != 0 {
			t.Fatalf("positive overflow got (%d,%t)", v, ok)
		}
	}
	for i := range tables {
		tables[i] = make([]Row, 256)
	}
	// 256^8 equals 2^64. No enumeration even when the result cancels.
	if v, ok := Try(tables, edges, literal(1)); ok || v != 0 {
		t.Fatalf("overflowing count got (%d,%t)", v, ok)
	}
	if v, ok := Try(tables, edges, binary("-", x, x)); !ok || v != 0 {
		t.Fatalf("cancellation got (%d,%t)", v, ok)
	}
	// A signed constant fits even though the unsigned count is 2^63.
	tables[0] = tables[0][:128]
	for i := range edges {
		edges[i].Op = "*"
	}
	if v, ok := Try(tables, edges, literal(-1)); !ok || v != -1<<63 {
		t.Fatalf("signed constant got (%d,%t)", v, ok)
	}
	if v, ok := Try(tables, edges, literal(1)); ok || v != 0 {
		t.Fatalf("positive count overflow got (%d,%t)", v, ok)
	}
}

func TestRepeatedPowersAndCoefficients(t *testing.T) {
	// A balanced expression with 48 leaves and 95 nodes.
	var power func(int) *Expr
	power = func(n int) *Expr {
		if n == 1 {
			return field(0, 0)
		}
		return binary("*", power(n/2), power(n-n/2))
	}
	compareSmall(t, [][]Row{{{-1}, {1}, {0}, {2}}}, nil, power(48))
	compareSmall(t, [][]Row{{{1000000, 0}}}, nil, binary("*", power(47), field(0, 1)))
	rows := [][]Row{{{1000000}}}
	if v, ok := Try(rows, nil, power(4)); ok || v != 0 {
		t.Fatalf("fourth power overflow got (%d,%t)", v, ok)
	}
	coefficient := literal(-32768)
	for i := 0; i < 3; i++ {
		coefficient = binary("*", coefficient, literal(65536))
	}
	compareSmall(t, rows, nil, coefficient)
	for _, expr := range []*Expr{
		binary("*", coefficient, literal(-1)),
		binary("-", coefficient, literal(1)),
		binary("*", coefficient, binary("-", literal(0), literal(1))),
	} {
		if v, ok := Try(rows, nil, expr); ok || v != 0 {
			t.Fatalf("coefficient overflow got (%d,%t)", v, ok)
		}
	}
}

func TestAggregateOverflow(t *testing.T) {
	v := field(1, 1)
	cube := binary("*", v, binary("*", v, v))
	// Each group fits. The prefix for parent 2 reaches 10^19.
	child := make([]Row, 10)
	for i := range child {
		child[i] = Row{int64(i / 5), 1000000}
	}
	tables := [][]Row{{{1}, {2}}, child}
	for _, op := range []string{">", "!="} {
		if op == "!=" {
			// Total 9*10^18 fits, but excluding -10^18 overflows.
			tables[0] = []Row{{-1}, {0}, {1}}
			tables[1] = append(child, Row{-1, -1000000})
		}
		edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}
		if brute(tables, edges, cube).IsInt64() {
			t.Fatal("invalid overflow fixture")
		}
		if got, ok := Try(tables, edges, cube); ok || got != 0 {
			t.Fatalf("overflow for %s got (%d,%t)", op, got, ok)
		}
	}
}
