package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// The reference updates fresh state slots from the complete previous state.
func literalSteps(initial []int64, schedule [][][]int64, ticks int64) []*big.Int {
	state := make([]*big.Int, len(initial))
	for i, v := range initial {
		state[i] = big.NewInt(v)
	}
	for tick := int64(0); tick < ticks; tick++ {
		next := make([]*big.Int, len(initial))
		for i, row := range schedule[tick%int64(len(schedule))] {
			total := big.NewInt(row[len(state)])
			for j, value := range state {
				term := new(big.Int).Mul(big.NewInt(row[j]), value)
				total = new(big.Int).Add(total, term)
			}
			next[i] = total
		}
		state = next
	}
	return state
}

func expectAdvance(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	before := slices.Clone(state)
	rows := make([][]int64, 0, len(schedule)*len(state))
	for _, step := range schedule {
		for _, row := range step {
			rows = append(rows, slices.Clone(row))
		}
	}
	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != len(want) {
		t.Fatalf("ticks %d, expected %d fields, received %d with success %v", ticks, len(want), len(got), ok)
	}
	if !slices.Equal(state, before) {
		t.Fatal("initial state changed")
	}
	for i, step := range schedule {
		for j, row := range step {
			if !slices.Equal(row, rows[i*len(state)+j]) {
				t.Fatalf("step %d row %d changed", i, j)
			}
		}
	}
	for i, value := range got {
		if value == nil || value.Cmp(want[i]) != 0 {
			t.Fatalf("ticks %d field %d got %v want %v", ticks, i, value, want[i])
		}
		// A later output must still be correct after an earlier one is edited.
		value.SetInt64(1234567)
	}
}

func TestSmallSchedules(t *testing.T) {
	rng := rand.New(rand.NewSource(271048))
	for sample := 0; sample < 320; sample++ {
		d, length := 1+rng.Intn(6), 1+rng.Intn(16)
		if sample < 16 {
			d, length = sample+1, 16
		}
		state := make([]int64, d)
		for i := range state {
			state[i] = int64(rng.Intn(2000001) - 1000000)
		}
		schedule := make([][][]int64, length)
		for i := range schedule {
			step := make([][]int64, d)
			for j := range step {
				row := make([]int64, d+1)
				for k := range row {
					row[k] = int64(rng.Intn(7) - 3)
				}
				if rng.Intn(7) == 0 {
					clear(row[:d])
				}
				step[j] = row
			}
			schedule[i] = step
		}
		ticks := int64(rng.Intn(5*length + 1))
		expectAdvance(t, state, schedule, ticks, literalSteps(state, schedule, ticks))
	}
}

func TestSimultaneousAndPartial(t *testing.T) {
	state := []int64{-11, 5}
	schedule := [][][]int64{
		{{0, 1, 2}, {1, 0, -3}},
		{{-1, 1, 1}, {0, 0, 7}},
		{{1, 1, 0}, {1, -1, -4}},
	}
	for ticks := int64(0); ticks < 23; ticks++ {
		expectAdvance(t, state, schedule, ticks, literalSteps(state, schedule, ticks))
	}
}

func TestLongSchedules(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	// Sum 0 through horizon-1, using the old counter on each tick.
	expectAdvance(t, []int64{0, 0}, [][][]int64{{{1, 0, 1}, {1, 1, 0}}}, horizon,
		[]*big.Int{big.NewInt(horizon), new(big.Int).Binomial(horizon, 2)})

	// The first odd step swaps the slots. Every pair then adds three to both.
	increase := 3 * ((horizon - 1) / 2)
	expectAdvance(t, []int64{7, 9}, [][][]int64{{{0, 1, -2}, {1, 0, 5}}}, horizon-1,
		[]*big.Int{big.NewInt(7 + increase), big.NewInt(12 + increase)})

	// A full period adds a million to x, reflects y about 21 and resets z.
	// Both horizons leave one extra swap after the complete periods.
	swap := [][]int64{{0, 1, 0, 0}, {1, 0, 0, 0}, {0, 0, 1, 0}}
	change := [][]int64{{-1, 0, 0, 42}, {0, 1, 0, 1_000_000}, {0, 0, 0, -9}}
	for _, ticks := range []int64{horizon, horizon - 3} {
		x := new(big.Int).Mul(big.NewInt(ticks/3), big.NewInt(1_000_000))
		y := int64(9)
		if (ticks/3)&1 == 1 {
			y = 33
		}
		expectAdvance(t, []int64{-5, 9, 4}, [][][]int64{swap, change, swap}, ticks,
			[]*big.Int{big.NewInt(y), new(big.Int).Sub(x, big.NewInt(5)), big.NewInt(-9)})
	}
}

func TestFullWidthStep(t *testing.T) {
	state := make([]int64, 16)
	step := make([][]int64, 16)
	for i := range state {
		state[i] = 1_000_000
		step[i] = make([]int64, 17)
		for j := range step[i] {
			step[i][j] = 1_000_000
			if i%2 == 1 {
				step[i][j] = -1_000_000
			}
		}
	}
	schedule := [][][]int64{step}
	for _, ticks := range []int64{1, 2, 17} {
		expectAdvance(t, state, schedule, ticks, literalSteps(state, schedule, ticks))
	}
}

func TestCancellationAtLimit(t *testing.T) {
	// The state (1, -1) is an eigenvector with eigenvalue 2. The last
	// multiplication has terms wider than 4096 bits but a valid difference.
	step := [][]int64{{900002, 900000, 0}, {-900000, -899998, 0}}
	top := new(big.Int).Lsh(big.NewInt(1), 4095)
	expectAdvance(t, []int64{1, -1}, [][][]int64{step}, 4095,
		[]*big.Int{top, new(big.Int).Neg(top)})

	// Here cancellation is needed in the last square of the map itself.
	schedule := [][][]int64{{{962500, 900000, 0}, {-900000, -837500, 0}}}
	state := []int64{1, 0}
	expectAdvance(t, state, schedule, 256, literalSteps(state, schedule, 256))
}

func TestGrowthCutoff(t *testing.T) {
	doubling := [][][]int64{{{2, 0}}}
	expectAdvance(t, []int64{-1}, doubling, 63, []*big.Int{big.NewInt(-1 << 63)})
	expectAdvance(t, []int64{1}, doubling, 4095,
		[]*big.Int{new(big.Int).Lsh(big.NewInt(1), 4095)})
	for _, pair := range [][2]int64{{2, 4095}, {1, 4096}, {0, 4096}, {1, 1_000_000_000_000_000}} {
		if value, ok := Advance([]int64{pair[0]}, doubling, pair[1]); ok || value != nil {
			t.Fatalf("expected growth cutoff for %v", pair)
		}
	}
	// The full periods fit. Only the final partial period exceeds the cap.
	alternating := [][][]int64{{{2, 0}}, {{1, 0}}}
	expectAdvance(t, []int64{1}, alternating, 8190, []*big.Int{new(big.Int).Lsh(big.NewInt(1), 4095)})
	if value, ok := Advance([]int64{1}, alternating, 8191); ok || value != nil {
		t.Fatal("expected growth cutoff in the partial period")
	}
}
