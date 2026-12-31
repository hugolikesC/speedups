package engine

import (
	"math/big"
	"testing"
)

// Keep every old field until the next state is complete. This reference
// uses the literal steps, never the candidate's period or arithmetic code.
func btOracle(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	x := make([]*big.Int, len(state))
	for i, v := range state {
		x[i] = big.NewInt(v)
	}
	for t := int64(0); t < ticks; t++ {
		step := schedule[t%int64(len(schedule))]
		next := make([]*big.Int, len(x))
		for i, row := range step {
			sum := big.NewInt(row[len(x)])
			for j, v := range x {
				if row[j] != 0 {
					var product big.Int
					product.Mul(big.NewInt(row[j]), v)
					sum.Add(sum, &product)
				}
			}
			next[i] = sum
		}
		x = next
	}
	return x
}

func btRequire(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []int64) {
	t.Helper()
	got, ok := Try(state, schedule, ticks)
	if !ok || len(got) != len(want) {
		t.Fatalf("unexpected decline or length at %d steps, got %v", ticks, got)
	}
	for i, v := range want {
		if got[i] != v {
			t.Fatalf("at %d steps from %v got %v, want %v", ticks, state, got, want)
		}
	}
}

func btCompare(t *testing.T, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	exact := btOracle(state, schedule, ticks)
	want := make([]int64, len(state))
	for i, v := range exact {
		if !v.IsInt64() {
			t.Fatal("unbounded small fixture")
		}
		want[i] = v.Int64()
	}
	btRequire(t, state, schedule, ticks, want)
}

func TestBTBoundedSchedules(t *testing.T) {
	seed := int64(27119)
	draw := func(n int64) int64 {
		seed = seed * 48271 % 2147483647
		return seed % n
	}
	// At most 23 literal steps, with per-row absolute linear sum at most
	// five. All magnitudes are bounded by 14 times 5 to the power 23.
	for trial := 0; trial < 336; trial++ {
		d := 1 + int(draw(5))
		p := 1 + int(draw(5))
		state := make([]int64, d)
		for i := range state {
			state[i] = draw(25) - 12
		}
		schedule := make([][][]int64, p)
		for k := range schedule {
			step := make([][]int64, d)
			for i := range step {
				row := make([]int64, d+1)
				for j := 0; j < d; j++ {
					row[j] = draw(3) - 1
				}
				row[d] = draw(15) - 7
				step[i] = row
			}
			schedule[k] = step
		}
		btCompare(t, state, schedule, int64(trial%24))
	}
	// Exercise every supported dimension and period, including partial
	// periods. Each row is a signed copy or reset with an integer offset.
	for trial := 0; trial < 64; trial++ {
		d, p := 1+trial%16, 1+(7*trial)%16
		state := make([]int64, d)
		for i := range state {
			state[i] = draw(2000001) - 1000000
		}
		schedule := make([][][]int64, p)
		for k := range schedule {
			schedule[k] = make([][]int64, d)
			for i := range schedule[k] {
				row := make([]int64, d+1)
				row[draw(int64(d))] = draw(3) - 1
				row[d] = draw(2000001) - 1000000
				schedule[k][i] = row
			}
		}
		btCompare(t, state, schedule, 97+int64(trial))
	}
}

func TestBTOrderAndOwnership(t *testing.T) {
	state := []int64{2, -3, 5}
	steps := [][][]int64{
		{{0, 1, 0, 0}, {1, 0, 0, 1}, {0, 0, 1, -4}},
		{{1, 0, 0, 3}, {0, 1, 0, -2}, {1, 1, 1, 0}},
		{{0, 0, 0, -2}, {1, -1, 0, 0}, {0, 0, 1, 3}},
	}
	btRequire(t, state, steps, 1, []int64{-3, 3, 1})
	btRequire(t, state, steps, 2, []int64{0, 1, 1})
	for _, n := range []int64{0, 1, 2, 3, 4, 5, 8, 9, 26, 70, 91} {
		btCompare(t, state, steps, n)
	}
	got, ok := Try(state, steps, 0)
	if !ok || len(got) != 3 {
		t.Fatal("zero steps")
	}
	got[0] = 100
	if state[0] != 2 || state[1] != -3 || state[2] != 5 || steps[0][0][1] != 1 {
		t.Fatal("modified or aliased input")
	}
}

func TestBTLongHorizons(t *testing.T) {
	const h int64 = 1000000000000000
	// Two applications translate both fields by two.
	swap := [][][]int64{{{0, 1, 3}, {1, 0, -1}}}
	btRequire(t, []int64{4, -2}, swap, h, []int64{4 + h, -2 + h})
	btRequire(t, []int64{4, -2}, swap, h-1, []int64{h - 1, h + 1})

	// Each three-step period adds seven. Only the +5 step remains.
	phases := [][][]int64{{{1, 5}}, {{-1, 0}}, {{-1, 2}}}
	btRequire(t, []int64{-12}, phases, h, []int64{-12 + 7*(h/3) + 5})

	// Equal coordinates stay equal and gain three. The reset settles
	// after one step, while differences off the diagonal would triple.
	projected := [][][]int64{{{2, -1, 0, 3}, {-1, 2, 0, 3}, {0, 0, 0, 0}}}
	btRequire(t, []int64{4, 4, 17}, projected, h, []int64{4 + 3*h, 4 + 3*h, 0})

	// Eleven distinct phases force a period beyond the short probe.
	const d = 11
	state := make([]int64, d)
	step := make([][]int64, d)
	want := make([]int64, d)
	for i := range state {
		state[i] = int64(i)
		step[i] = make([]int64, d+1)
		step[i][(i+1)%d], step[i][d] = 1, 1
		want[i] = h + (int64(i)+h)%d
	}
	btRequire(t, state, [][][]int64{step}, h, want)

	// Add the old second field, then increase that field by one.
	const k int64 = 2000000000
	triangular := [][][]int64{{{1, 1, 0}, {0, 1, 1}}}
	btRequire(t, []int64{0, 0}, triangular, k, []int64{k * (k - 1) / 2, k})

	// The first two fields agree on every visited state. Their common
	// value is triangular even though the full matrix has a growing mode.
	coincident := [][][]int64{{{2, -1, 1, 0}, {-1, 2, 1, 0}, {0, 0, 1, 1}}}
	for _, n := range []int64{1<<32 - 1, 1 << 32} {
		half := n / 2
		expected := half * (n - 1 + n%2)
		btRequire(t, []int64{0, 0, 0}, coincident, n, []int64{expected, expected, n})
	}
	if v, ok := Try([]int64{0, 0, 0}, coincident, 1<<32+1); ok || v != nil {
		t.Fatal("accepted an unrepresentable triangular number")
	}
}

func TestBTGrowth(t *testing.T) {
	twice := [][][]int64{{{2, 0}}}
	btRequire(t, []int64{1}, twice, 62, []int64{1 << 62})
	btRequire(t, []int64{-1}, twice, 63, []int64{btMin})
	btRequire(t, []int64{0}, twice, 1000000000000000, []int64{0})
	exact := btOracle([]int64{1}, twice, 64)
	if exact[0].IsInt64() || exact[0].BitLen() != 65 {
		t.Fatal("expected exactly 2 to the power 64")
	}
	for _, n := range []int64{63, 64, 1000000000000000} {
		if v, ok := Try([]int64{1}, twice, n); ok || v != nil {
			t.Fatalf("accepted an oversized result at %d", n)
		}
	}
}

func TestBTSignedGuards(t *testing.T) {
	edge := []int64{btMin, btMin + 1, -1 << 32, -3, -2, -1, 0, 1, 2, 3, 1 << 32, btMax - 1, btMax}
	for _, a := range edge {
		for _, b := range edge {
			x, y := big.NewInt(a), big.NewInt(b)
			diff := new(big.Int).Sub(x, y)
			sub, ok := btSubtract(a, b)
			if ok != diff.IsInt64() || (ok && sub != diff.Int64()) {
				t.Fatalf("subtraction %d %d", a, b)
			}
			product := new(big.Int).Mul(x, y)
			for _, c := range edge {
				sum := new(big.Int).Add(product, big.NewInt(c))
				got, valid := btAddProduct(c, a, b)
				if valid != (product.IsInt64() && sum.IsInt64()) || (valid && got != sum.Int64()) {
					t.Fatalf("multiply and add %d %d %d", c, a, b)
				}
			}
		}
	}
}
