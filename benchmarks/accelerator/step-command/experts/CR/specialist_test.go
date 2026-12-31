package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Reconstruct the generated row layout using calibration values in grams.
func blendSchedule(lightBulk, darkBulk, lightTrim, darkTrim, finish, preload, ratio int64) [][][]int64 {
	empty := []int64{0, 0, 0, 0, 0, 0, 0, 0}
	mix := []int64{0, 0, 1, 0, 0, 0, 0, 0}
	receive := []int64{0, 0, 0, 1, 0, 0, 0, 0}
	bag := []int64{0, 0, 0, 0, 1, 0, 0, 0}
	balance := []int64{0, 0, 0, 0, 0, 1, 0, 0}
	wait := []int64{1, 1, 0, 0, 0, 0, 1, 0}
	return [][][]int64{
		{
			{1, 0, 0, 0, 0, 0, 0, lightBulk},
			{0, 1, 0, 0, 0, 0, 0, darkBulk},
			mix, receive, bag, balance, wait,
		},
		{
			{1, 0, 0, 0, 0, 0, 0, lightTrim},
			{0, 1, 0, 0, 0, 0, 0, darkTrim},
			empty, {0, 0, 1, 1, 0, 0, 0, 0}, bag, balance, wait,
		},
		{
			empty, {0, 1, 0, 0, 0, 0, 0, finish},
			{1, 0, 1, 0, 0, 0, 0, 0}, empty, {0, 0, 0, 1, 1, 0, 0, 0}, balance, wait,
		},
		{
			{1, 0, 0, 0, 0, 0, 0, preload}, empty,
			{0, 1, 1, 0, 0, 0, 0, 0}, receive, bag, {0, ratio, -1, 0, 0, 1, 0, 0}, wait,
		},
	}
}

// The largest literal trace here has 129 ticks. Every row reads the old state.
func literalBlend(start []int64, schedule [][][]int64, ticks int) []int64 {
	old := slices.Clone(start)
	for tick := 0; tick < ticks; tick++ {
		step := schedule[tick%len(schedule)]
		next := make([]int64, len(old))
		for i, row := range step {
			next[i] = row[len(old)]
			for j, v := range old {
				next[i] += row[j] * v
			}
		}
		old = next
	}
	return old
}

func expectBlend(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []int64) {
	t.Helper()
	initial := slices.Clone(state)
	before := make([][][]int64, len(schedule))
	for k, step := range schedule {
		for _, row := range step {
			before[k] = append(before[k], slices.Clone(row))
		}
	}
	got := Advance(state, schedule, ticks)
	if len(got) != len(want) {
		t.Fatalf("at %d ticks got %d fields, want %d", ticks, len(got), len(want))
	}
	for i, v := range want {
		if got[i] == nil || got[i].Cmp(big.NewInt(v)) != 0 {
			t.Fatalf("at %d ticks field %d got %v, want %d", ticks, i, got[i], v)
		}
		for j := 0; j < i; j++ {
			if got[i] == got[j] {
				t.Fatalf("fields %d and %d share a receiver", i, j)
			}
		}
	}
	if !slices.Equal(state, initial) {
		t.Fatal("changed the initial state")
	}
	for k, step := range before {
		for i, row := range step {
			if !slices.Equal(row, schedule[k][i]) {
				t.Fatalf("changed step %d row %d", k, i)
			}
		}
	}
}

func TestBlendPhases(t *testing.T) {
	trials := []struct {
		state []int64
		steps [][][]int64
	}{
		{[]int64{50, 0, 4468, 0, 0, 0, 0}, blendSchedule(3418, 855, 125, 40, 5, 50, 4)},
		{[]int64{79, 2, 6000, 63, 0, 0, 0}, blendSchedule(4780, 940, 150, 50, 10, 70, 5)},
		{[]int64{79, 13, 8883, 137, 0, 0, 0}, blendSchedule(7390, 1201, 160, 58, 11, 67, 6)},
		{[]int64{112, 15, 12271, 255, 0, 0, 0}, blendSchedule(10512, 1485, 125, 40, 5, 81, 7)},
	}
	for _, trial := range trials {
		for ticks := 0; ticks <= 129; ticks++ {
			want := literalBlend(trial.state, trial.steps, ticks)
			expectBlend(t, trial.state, trial.steps, int64(ticks), want)
		}
		// At the same phase after two and three periods, the first four
		// fields coincide. The last three therefore gain a fixed increment.
		const end int64 = 1_000_000_000_000_000
		for ticks := end - 3; ticks <= end; ticks++ {
			tail := int(ticks % 4)
			two := literalBlend(trial.state, trial.steps, 8+tail)
			three := literalBlend(trial.state, trial.steps, 12+tail)
			if !slices.Equal(two[:4], three[:4]) {
				t.Fatal("equipment did not settle after two periods")
			}
			want := make([]int64, len(two))
			for i := range want {
				want[i] = two[i] + (ticks/4-2)*(three[i]-two[i])
			}
			expectBlend(t, trial.state, trial.steps, ticks, want)
		}
	}
}

func TestBlendLargestDoses(t *testing.T) {
	start := []int64{112, 15, 12271, 255, 0, 0, 0}
	steps := blendSchedule(10512, 1485, 125, 40, 5, 81, 7)
	// Per cycle the line takes in 12248 grams. Subtracting final stock
	// from opening stock adds 324 grams. The first imbalance is 66,
	// followed by -8 per cycle. Waiting starts at 26085 then repeats 25932.
	want := []int64{
		81, 0, 12248, 0,
		3_062_000_000_000_000_324,
		-1_999_999_999_999_926,
		6_483_000_000_000_000_153,
	}
	expectBlend(t, start, steps, 1_000_000_000_000_000, want)
}
