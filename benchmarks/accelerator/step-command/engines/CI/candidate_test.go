package engine

import (
	"math/big"
	"slices"
	"testing"
)

// The reference only receives short horizons and uses separate old and new
// vectors. All products and sums are calculated with arbitrary precision.
func ciReference(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	before := make([]*big.Int, len(state))
	for i, x := range state {
		before[i] = big.NewInt(x)
	}
	for tick := int64(0); tick < ticks; tick++ {
		step := schedule[tick%int64(len(schedule))]
		after := make([]*big.Int, len(state))
		for i, row := range step {
			sum := big.NewInt(row[len(state)])
			for j, old := range before {
				var product big.Int
				product.Mul(big.NewInt(row[j]), old)
				sum.Add(sum, &product)
			}
			after[i] = sum
		}
		before = after
	}
	return before
}

func ciExpect(t *testing.T, x []int64, schedule [][][]int64, ticks int64, want []int64) {
	t.Helper()
	saved := slices.Clone(x)
	matrices := make([][][]int64, len(schedule))
	for k, m := range schedule {
		matrices[k] = make([][]int64, len(m))
		for i, r := range m {
			matrices[k][i] = slices.Clone(r)
		}
	}
	got, ok := Try(x, schedule, ticks)
	if !ok || !slices.Equal(got, want) {
		t.Fatalf("ticks %d, input %v, got %v (%t), want %v", ticks, saved, got, ok, want)
	}
	got[0] = 4000001
	if !slices.Equal(x, saved) {
		t.Fatal("changed input state or returned an alias")
	}
	for k, m := range matrices {
		for i, r := range m {
			if !slices.Equal(schedule[k][i], r) {
				t.Fatal("changed schedule or returned an alias")
			}
		}
	}
}

func TestCISmallSchedules(t *testing.T) {
	seed := int64(719017)
	draw := func(n int) int {
		seed = seed * 48271 % 2147483647
		return int(seed % int64(n))
	}
	for trial := 0; trial < 384; trial++ {
		d, p := 1+draw(8), 1+draw(16)
		if trial%29 == 0 {
			d = 16
		}
		x := make([]int64, d)
		for i := range x {
			x[i] = int64(draw(19) - 9)
		}
		schedule := make([][][]int64, p)
		for k := range schedule {
			step := make([][]int64, d)
			for i := range step {
				row := make([]int64, d+1)
				// At most two unit contributions and a bounded offset.
				if draw(6) != 0 {
					row[draw(d)] += int64(2*draw(2) - 1)
					if draw(2) == 1 {
						row[draw(d)] += int64(2*draw(2) - 1)
					}
				}
				row[d] = int64(draw(7) - 3)
				step[i] = row
			}
			schedule[k] = step
		}
		ticks := int64(trial % 45)
		want := make([]int64, d)
		for i, v := range ciReference(x, schedule, ticks) {
			if !v.IsInt64() {
				t.Fatal("unexpected reference growth")
			}
			want[i] = v.Int64()
		}
		ciExpect(t, x, schedule, ticks, want)
	}
}

func TestCILongSchedules(t *testing.T) {
	const h int64 = 1000000000000000
	q := h / 3
	// A full period advances (x,y) by (1,5). One step remains.
	triple := [][][]int64{
		{{1, 0, 2}, {-1, 1, 0}},
		{{1, 0, -2}, {1, 1, 3}},
		{{1, 0, 1}, {0, 1, 0}},
	}
	ciExpect(t, []int64{-13, 22}, triple, h, []int64{q - 11, 4*q + 35})

	// Three rotations add one to every field.
	rotate := [][][]int64{{{0, 1, 0, 2}, {0, 0, 1, -5}, {1, 0, 0, 4}}}
	ciExpect(t, []int64{7, -3, 11}, rotate, h, []int64{q - 1, q + 6, q + 11})
	// The first coordinate is fixed despite its rapidly growing coefficient.
	hidden := [][][]int64{{
		{1000000, 0, 0, 0, -999999},
		{0, 0, 1, 0, 2},
		{0, 0, 0, 1, -5},
		{0, 1, 0, 0, 4},
	}}
	ciExpect(t, []int64{1, 7, -3, 11}, hidden, h, []int64{1, q - 1, q + 6, q + 11})
	ciExpect(t, []int64{1, 9}, [][][]int64{{{1000000, 0, -999999}, {0, 1, -3}}}, h, []int64{1, 9 - 3*h})
	ciExpect(t, []int64{-8}, [][][]int64{{{-1, 6}}}, h-1, []int64{14})
	ciExpect(t, []int64{3, 5}, [][][]int64{{{0, 0, -9}, {0, 0, 0}}}, h, []int64{-9, 0})
	const steps int64 = 1000000000
	triangle := [][][]int64{{{1, 0, 0, 0}, {1, 1, 0, 0}, {0, 1, 1, 0}}}
	ciExpect(t, []int64{1, 2, 3}, triangle, steps, []int64{1, 2 + steps, 3 + 2*steps + steps*(steps-1)/2})
}

func TestCIBounds(t *testing.T) {
	double := [][][]int64{{{2, 0}}}
	ciExpect(t, []int64{-1}, double, 63, []int64{-1 << 63})
	ciExpect(t, []int64{0}, [][][]int64{{{2, 1}}}, 63, []int64{1<<63 - 1})
	const h int64 = 1000000000000000
	// The second step clears the temporary. An extra first step exposes
	// an unrepresentable value even though the period totals still fit.
	reset := [][][]int64{{{1, 0, 0}, {1000000, 0, 0}}, {{1, 0, 3}, {0, 0, 0}}}
	ciExpect(t, []int64{0, 0}, reset, h, []int64{3 * (h / 2), 0})
	if got, ok := Try([]int64{0, 0}, reset, h-1); ok || got != nil {
		t.Fatal("accepted oversized residual step")
	}
	for _, example := range []struct {
		start    int64
		steps    int64
		schedule [][][]int64
	}{
		{1, 63, double},
		{-1, 64, double},
		{1, h, double},
		{0, h, [][][]int64{{{1, 1000000}}}},
		{0, h, [][][]int64{{{1, -1000000}}}},
	} {
		got, ok := Try([]int64{example.start}, example.schedule, example.steps)
		if ok || got != nil {
			t.Fatalf("oversized result accepted for %v", example)
		}
	}
}

func TestCIDenseCancellation(t *testing.T) {
	// Identical rows map every vector onto the constant vectors. Their
	// alternating signs then annihilate every constant vector.
	step := make([][]int64, 16)
	state := make([]int64, 16)
	for i := range state {
		state[i] = int64(1-2*(i%2)) * 1000000
	}
	for i := range step {
		step[i] = append(slices.Clone(state), 0)
	}
	ciExpect(t, state, [][][]int64{step}, 1000000000000000, make([]int64, 16))
}

func TestCIArithmetic(t *testing.T) {
	values := []int64{-1 << 63, -1<<63 + 1, -1 << 32, -1 << 31, -3, -2, -1, 0, 1, 2, 3, 1<<31 - 1, 1 << 31, 1 << 32, 1<<63 - 2, 1<<63 - 1}
	for _, a := range values {
		for _, b := range values {
			product := new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
			for _, offset := range values {
				want := new(big.Int).Add(product, big.NewInt(offset))
				got, ok := ciAccumulate(offset, a, b)
				if ok && (!want.IsInt64() || got != want.Int64()) {
					t.Fatalf("inexact acceptance for %d + %d * %d", offset, a, b)
				}
				if !ok && product.IsInt64() && want.IsInt64() {
					t.Fatalf("bounded arithmetic declined for %d + %d * %d", offset, a, b)
				}
			}
		}
	}
}
