package engine

import (
	"math/big"
	"reflect"
	"testing"
)

func sampleInt(v int64) *Expr              { return &Expr{Op: "int", Value: v} }
func sampleVar(i int) *Expr                { return &Expr{Op: "var", Index: i} }
func sampleOp(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

func samplePower(e *Expr, p int) *Expr {
	a := sampleInt(1)
	for i := 0; i < p; i++ {
		a = sampleOp("*", a, e)
	}
	return a
}

func sampleFalling(index, p int) *Expr {
	a := sampleInt(1)
	for k := 0; k < p; k++ {
		a = sampleOp("*", a, sampleOp("-", sampleVar(index), sampleInt(int64(k))))
	}
	return a
}

func literalValue(e *Expr, indices *[5]int64) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "var":
		return big.NewInt(indices[e.Index])
	}
	x := literalValue(e.L, indices)
	y := literalValue(e.R, indices)
	switch e.Op {
	case "+":
		return x.Add(x, y)
	case "-":
		return x.Sub(x, y)
	case "*":
		return x.Mul(x, y)
	}
	panic("unknown operation")
}

// Only used on tiny inputs. The running bound is checked before recursion.
func literalTotal(bounds [][]int64, e *Expr) *big.Int {
	var indices [5]int64
	total := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(bounds) {
			total.Add(total, literalValue(e, &indices))
			return
		}
		end := bounds[i][0]
		for j, m := range bounds[i][1:] {
			end += m * indices[j]
		}
		if end > 64 {
			panic("nonlocal input in literal check")
		}
		for v := int64(0); v < end; v++ {
			indices[i] = v
			visit(i + 1)
		}
	}
	visit(0)
	return total
}

func smallStops(d, trial int) [][]int64 {
	b := make([][]int64, d)
	round := trial / 6
	for i := range b {
		row := make([]int64, i+1)
		b[i] = row
		switch trial % 6 {
		case 0:
			row[0] = int64(1 + (round+i)%3)
		case 1:
			row[0] = 2
			if i > 0 {
				row[0] = int64(round % 2)
				row[i] = 1
			}
		case 2:
			row[0] = int64(1 + round%2)
			if i > 0 {
				row[i] = 1
			}
		case 3:
			row[0] = 2
			if i == d-1 {
				for j := 1; j <= i; j++ {
					row[j] = int64(1 + (round+3*j)%8)
				}
			}
		case 4:
			row[0] = int64(round % 3)
			if i > 0 {
				row[0] = int64((round + i) % 2)
				row[1] = int64((i + round) % 3)
			}
		case 5:
			if i == 0 {
				row[0] = 2
			} else {
				row[0] = 1
				row[i] = 1
				if i >= 2 {
					row[i-1] = 1
				}
			}
		}
	}
	return b
}

func smallBody(d, trial int) *Expr {
	degree := (trial / 6) % (11 - d)
	coefficient := int64(1 + trial%7)
	if trial%2 == 1 {
		coefficient = -coefficient
	}
	body := sampleInt(coefficient)
	for j := 0; j < degree; j++ {
		index := (trial + j) % d
		factor := sampleVar(index)
		switch (trial + j) % 4 {
		case 0:
			factor = sampleOp("-", factor, sampleInt(int64(1+j%3)))
		case 1:
			factor = sampleOp("+", factor, sampleVar((index+1)%d))
		case 2:
			factor = sampleOp("*", factor, sampleInt(-1_000_000))
		case 3:
			factor = sampleOp("-", sampleInt(2), factor)
		}
		body = sampleOp("*", body, factor)
	}
	return sampleOp("-", body, sampleInt(int64(trial%11)-5))
}

func TestLiteralComparison(t *testing.T) {
	for d := 1; d <= 5; d++ {
		for trial := 0; trial < 72; trial++ {
			b := smallStops(d, trial)
			e := smallBody(d, trial)
			want := literalTotal(b, e)
			if got := Solve(b, e); got == nil || got.Cmp(want) != 0 {
				t.Fatalf("dimension %d trial %d got %v want %v", d, trial, got, want)
			}
		}
	}

	shared := sampleOp("-", sampleVar(0), sampleVar(1))
	examples := []struct {
		b [][]int64
		e *Expr
	}{
		{[][]int64{{5}, {0, 3}}, samplePower(sampleVar(0), 8)},
		{[][]int64{{4}, {1, 2}}, samplePower(sampleVar(1), 8)},
		{[][]int64{{8}}, samplePower(sampleVar(0), 9)},
		{[][]int64{{0}}, sampleInt(-13)},
		{[][]int64{{1}}, sampleInt(-13)},
		{[][]int64{{1}, {1, 8}, {0, 8, 7}}, sampleInt(99)},
		{[][]int64{{1}, {3, 8}, {1, 7, 0}}, sampleOp("+", sampleVar(0), sampleVar(1))},
		{[][]int64{{3}, {2, 1}}, sampleOp("*", shared, shared)},
		{[][]int64{{3}, {2, 1}}, sampleOp("-", shared, shared)},
		{[][]int64{{3}, {2, 1}}, sampleOp("-", sampleInt(0), shared)},
		{[][]int64{{2}, {2, 2}, {0, 8, 7}}, samplePower(sampleVar(2), 7)},
		{[][]int64{{2}, {2, 1}, {1, 1, 1}, {1, 1, 1, 1}, {1, 1, 1, 1, 1}}, samplePower(sampleVar(4), 5)},
	}
	for i, c := range examples {
		want := literalTotal(c.b, c.e)
		if got := Solve(c.b, c.e); got == nil || got.Cmp(want) != 0 {
			t.Fatalf("explicit case %d got %v want %v", i, got, want)
		}
	}
}

func TestLargeCountingIdentities(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	check := func(label string, b [][]int64, e *Expr, want *big.Int) {
		t.Helper()
		if got := Solve(b, e); got == nil || got.Cmp(want) != 0 {
			t.Fatalf("%s got %v want %v", label, got, want)
		}
	}
	choose := func(k, scale int64) *big.Int {
		return new(big.Int).Mul(big.NewInt(scale), new(big.Int).Binomial(n, k))
	}

	// Each falling factorial of order k counts k! times a subset count.
	// Every strictly larger enclosing index increases the subset size by one.
	check("one loop", [][]int64{{n}}, sampleFalling(0, 9), choose(10, 362880))
	check("dependent eighth", [][]int64{{n}, {0, 1}}, sampleFalling(1, 8), choose(10, 40320))
	ladder := [][]int64{{n}, {0, 1}, {0, 0, 1}, {0, 0, 0, 1}, {0, 0, 0, 0, 1}}
	check("five decreasing", ladder, sampleFalling(4, 5), choose(10, 120))

	// x times the order-eight falling factorial gives order nine plus
	// eight copies of order eight. Each x has 8*x inner positions.
	weighted := new(big.Int).Add(choose(10, 8*362880), choose(9, 64*40320))
	check("outer eighth", [][]int64{{n}, {0, 8}}, sampleFalling(0, 8), weighted)

	// Summing inner lengths gives (2+8*x)*(6+11*x) for each outer x.
	volume := new(big.Int).Add(choose(1, 12), choose(2, 158))
	volume.Add(volume, choose(3, 176))
	check("mixed offsets", [][]int64{{n}, {2, 8}, {5, 3, 2}}, sampleInt(1), volume)

	rect := [][]int64{{n}, {n, 0}, {n, 0, 0}, {n, 0, 0, 0}, {n, 0, 0, 0, 0}}
	// (-10^6)^17 * (10^15)^5 = -10^177.
	negative := new(big.Int).Exp(big.NewInt(10), big.NewInt(177), nil)
	check("signed box", rect, samplePower(sampleInt(-1_000_000), 17), negative.Neg(negative))

	// Sum of the first b odd numbers is b squared. Subtract b at every
	// position to get zero even when all the earlier indices affect b.
	bExpr := sampleOp("*", sampleInt(1000), samplePower(sampleInt(1_000_000), 2))
	for j := 0; j < 4; j++ {
		bExpr = sampleOp("+", bExpr, sampleOp("*", sampleInt(8), sampleVar(j)))
	}
	odd := sampleOp("+", sampleOp("*", sampleInt(2), sampleVar(4)), sampleInt(1))
	dense := [][]int64{{n}, {n, 8}, {n, 8, 8}, {n, 8, 8, 8}, {n, 8, 8, 8, 8}}
	check("cancelling rows", dense, sampleOp("-", odd, bExpr), new(big.Int))

	// For four independent indices, b = n + 8*sum(indices) has mean
	// 17*n-16 and variance 64*(n*n-1)/3. Sum b squared over n^4 rows.
	mean := big.NewInt(17*n - 16)
	meanSquare := new(big.Int).Mul(mean, mean)
	variance := new(big.Int).Mul(big.NewInt(n-1), big.NewInt(n+1))
	variance.Mul(variance, big.NewInt(64))
	variance.Quo(variance, big.NewInt(3))
	full := new(big.Int).Add(meanSquare, variance)
	for j := 0; j < 4; j++ {
		full.Mul(full, big.NewInt(n))
	}
	check("all four slopes", [][]int64{{n}, {n, 0}, {n, 0, 0}, {n, 0, 0, 0}, {n, 8, 8, 8, 8}}, odd, full)
}

func copySample(e *Expr) *Expr {
	if e == nil {
		return nil
	}
	return &Expr{Op: e.Op, Value: e.Value, Index: e.Index, L: copySample(e.L), R: copySample(e.R)}
}

func TestOwnedResults(t *testing.T) {
	bounds := [][]int64{{10}, {3, 2}, {1, 1, 1}}
	before := [][]int64{{10}, {3, 2}, {1, 1, 1}}
	body := sampleOp("-", samplePower(sampleVar(2), 5), sampleInt(1_000_000))
	snapshot := copySample(body)
	want := literalTotal(bounds, body)
	a, b := Solve(bounds, body), Solve(bounds, body)
	if a == nil || b == nil || a == b || a.Cmp(want) != 0 || b.Cmp(want) != 0 {
		t.Fatal("expected two independently owned exact results")
	}
	a.Add(a, big.NewInt(17))
	if b.Cmp(want) != 0 || !reflect.DeepEqual(bounds, before) || !reflect.DeepEqual(body, snapshot) {
		t.Fatal("a result aliases another result or an input changed")
	}
}
