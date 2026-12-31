package engine

import (
	"math/big"
	"testing"
)

// Literal simultaneous assignments with a fresh vector at every small step.
func literalAY(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	x := make([]*big.Int, len(state))
	for i, v := range state {
		x[i] = big.NewInt(v)
	}
	for tick := int64(0); tick < ticks; tick++ {
		y := make([]*big.Int, len(x))
		for i, row := range schedule[tick%int64(len(schedule))] {
			y[i] = big.NewInt(row[len(x)])
			for j, value := range x {
				term := new(big.Int).Mul(big.NewInt(row[j]), value)
				y[i].Add(y[i], term)
			}
		}
		x = y
	}
	return x
}

func requireAY(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != len(want) {
		t.Fatalf("ticks %d got %v, success %v, want %v", ticks, got, ok, want)
	}
	for i, v := range got {
		if v == nil || v.Cmp(want[i]) != 0 {
			t.Fatalf("ticks %d field %d got %v, want %v", ticks, i, v, want[i])
		}
	}
}

func TestAYSmallSchedules(t *testing.T) {
	seed := int64(827)
	draw := func(n int64) int64 {
		seed = seed * 48271 % 2147483647
		return seed % n
	}
	for trial := range 320 {
		d, p := 1+int(draw(6)), 1+int(draw(8))
		ticks := draw(49)
		if trial%12 == 0 {
			p, ticks = 1, 64+draw(29)
		}
		if trial%53 == 1 {
			d, p, ticks = 16, 16, 47
		}
		state := make([]int64, d)
		for i := range state {
			state[i] = draw(19) - 9
		}
		schedule := make([][][]int64, p)
		for k := range schedule {
			step := make([][]int64, d)
			for i := range step {
				row := make([]int64, d+1)
				if draw(5) != 0 {
					for j := range d {
						row[j] = draw(5) - 2
					}
				}
				row[d] = draw(15) - 7
				step[i] = row
			}
			schedule[k] = step
		}
		requireAY(t, state, schedule, ticks, literalAY(state, schedule, ticks))
	}
}

func TestAYSwapsAndResets(t *testing.T) {
	state := []int64{-11, 5, 3}
	schedule := [][][]int64{
		{{0, 1, 0, 0}, {1, 0, 0, 0}, {0, 0, 0, -6}},
		{{-1, 0, 0, 4}, {0, 1, 1, 0}, {1, 0, 0, -3}},
		{{0, 0, 1, 0}, {0, 1, 0, 2}, {0, 0, 0, 1}},
	}
	for _, ticks := range []int64{0, 1, 2, 3, 4, 5, 6, 7, 8, 191, 192, 193, 194, 196} {
		requireAY(t, state, schedule, ticks, literalAY(state, schedule, ticks))
	}
	if state[0] != -11 || state[1] != 5 || state[2] != 3 || schedule[0][0][1] != 1 {
		t.Fatal("changed an input")
	}
}

func TestAYLongCounters(t *testing.T) {
	// Pascal's identity gives field i = C(ticks,i+1) after simultaneous updates.
	const d = 16
	step := make([][]int64, d)
	for i := range step {
		step[i] = make([]int64, d+1)
		step[i][i] = 1
		if i == 0 {
			step[i][d] = 1
		} else {
			step[i][i-1] = 1
		}
	}
	for _, ticks := range []int64{1_000_000_000_000_000, 999_999_999_999_999} {
		want := make([]*big.Int, d)
		for i := range want {
			want[i] = new(big.Int).Binomial(ticks, int64(i+1))
		}
		requireAY(t, make([]int64, d), [][][]int64{step}, ticks, want)
	}
}

func TestAYAlternatingOffsets(t *testing.T) {
	// Two steps add two to each of the first two fields. The third
	// returns to its old value and the last stays at its reset value.
	state := []int64{9, -5, 4, -7}
	schedule := [][][]int64{{
		{0, 1, 0, 0, 3}, {1, 0, 0, 0, -1},
		{0, 0, -1, 0, 2}, {0, 0, 0, 0, 5},
	}}
	const n int64 = 1_000_000_000_000_000
	requireAY(t, state, schedule, n, []*big.Int{
		big.NewInt(n + 9), big.NewInt(n - 5), big.NewInt(4), big.NewInt(5),
	})
	requireAY(t, state, schedule, n-1, []*big.Int{
		big.NewInt(n - 4), big.NewInt(n + 6), big.NewInt(-2), big.NewInt(5),
	})
}

func TestAYLongRotation(t *testing.T) {
	// One period rotates left and adds one to every field. The two tick
	// counts leave different rotations and different partial periods.
	schedule := [][][]int64{
		{{1, 0, 0, 7}, {0, 1, 0, -1}, {0, 0, 1, 4}},
		{{0, 1, 0, 0}, {0, 0, 1, 0}, {1, 0, 0, 0}},
		{{1, 0, 0, 2}, {0, 1, 0, -3}, {0, 0, 1, -6}},
	}
	state := []int64{5, -4, 9}
	const n int64 = 1_000_000_000_000_000
	const q = n / 3
	requireAY(t, state, schedule, n, []*big.Int{
		big.NewInt(q + 12), big.NewInt(q - 5), big.NewInt(q + 13),
	})
	requireAY(t, state, schedule, n-2, []*big.Int{
		big.NewInt(q - 1 + 4), big.NewInt(q - 1), big.NewInt(q - 1 + 16),
	})
}

func TestAYBitLimit(t *testing.T) {
	doubling := [][][]int64{{{2, 0}}}
	edge := new(big.Int).Lsh(big.NewInt(1), 4095)
	requireAY(t, []int64{1}, doubling, 4095, []*big.Int{edge})
	for _, ticks := range []int64{4096, 1_000_000_000_000_000} {
		if got, ok := Advance([]int64{1}, doubling, ticks); ok || got != nil {
			t.Fatalf("accepted oversized doubling at %d", ticks)
		}
	}
	// A final literal step may also exceed the limit.
	if got, ok := Advance([]int64{1}, [][][]int64{{{2, 0}}, {{1, 0}}}, 8191); ok || got != nil {
		t.Fatal("accepted an oversized residual step")
	}
	// Each complete period doubles both equal coordinates. The last step
	// cancels products wider than 4096 bits back to the exact boundary.
	schedule := [][][]int64{
		{{1_000_000, -999_999, 0}, {1, 0, 0}},
		{{0, 2, 0}, {0, 2, 0}},
	}
	requireAY(t, []int64{1, 1}, schedule, 8191, []*big.Int{edge, edge})
}
