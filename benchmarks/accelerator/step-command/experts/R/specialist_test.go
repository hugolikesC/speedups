package expert

import (
	"math/big"
	"slices"
	"testing"
)

func cameraSchedule(busy, quiet []int64) [][][]int64 {
	var steps [][][]int64
	for _, phase := range [][]int64{busy, quiet} {
		for i, events := range phase {
			if i+1 == len(phase) {
				steps = append(steps, [][]int64{
					{1, 0, 0, 0, 0, 0, 1},
					{0, 0, 0, 0, 0, 0, 0},
					{0, 0, 0, 0, 0, 0, 0},
					{0, 1, 0, 0, 0, 0, events},
					{0, 1, 0, 0, 1, 0, events},
					{0, 1, 1, 0, 0, 1, events},
				})
			} else {
				steps = append(steps, [][]int64{
					{1, 0, 0, 0, 0, 0, 0},
					{0, 1, 0, 0, 0, 0, events},
					{0, 1, 1, 0, 0, 0, events},
					{0, 0, 0, 1, 0, 0, 0},
					{0, 0, 0, 0, 1, 0, 0},
					{0, 0, 0, 0, 0, 1, 0},
				})
			}
		}
	}
	return steps
}

// Apply all six affine rows to the same old vector.
func literalCamera(state []int64, steps [][][]int64, ticks int) []int64 {
	for t := 0; t < ticks; t++ {
		next := make([]int64, len(state))
		for i, row := range steps[t%len(steps)] {
			next[i] = row[len(state)]
			for j, value := range state {
				next[i] += value * row[j]
			}
		}
		state = next
	}
	return state
}

func checkCamera(t *testing.T, state []int64, steps [][][]int64, ticks int64, want []int64) {
	t.Helper()
	initial := slices.Clone(state)
	saved := make([][][]int64, len(steps))
	for i, step := range steps {
		saved[i] = make([][]int64, len(step))
		for j, row := range step {
			saved[i][j] = slices.Clone(row)
		}
	}
	got := Advance(state, steps, ticks)
	if !slices.Equal(state, initial) {
		t.Fatalf("state changed at %d seconds", ticks)
	}
	for i, step := range steps {
		if len(step) != len(saved[i]) {
			t.Fatalf("step %d changed size", i)
		}
		for j, row := range step {
			if !slices.Equal(row, saved[i][j]) {
				t.Fatalf("step %d row %d was modified", i, j)
			}
		}
	}
	if len(got) != len(want) {
		t.Fatalf("received %d counters, expected %d", len(got), len(want))
	}
	for i, x := range got {
		if x == nil || x.Cmp(big.NewInt(want[i])) != 0 {
			t.Fatalf("at %d seconds field %d got %v, want %d", ticks, i, x, want[i])
		}
	}
}

func TestCameraBoundaries(t *testing.T) {
	busy := []int64{21, 20, 23, 22}
	quiet := []int64{4, 7, 6, 5, 7, 4}
	for b := 2; b <= 4; b++ {
		for q := b + 1; q <= 6; q++ {
			steps := cameraSchedule(busy[:b], quiet[:q])
			for _, state := range [][]int64{
				{7, 6, 9, 12, 84, 210},
				{200, 200, 600, 240, 48000, 168000},
			} {
				for ticks := 0; ticks <= 3*len(steps); ticks++ {
					want := literalCamera(state, steps, ticks)
					checkCamera(t, state, steps, int64(ticks), want)
				}
			}
		}
	}
}

func TestCameraLong(t *testing.T) {
	state := []int64{7, 6, 9, 12, 84, 210}
	steps := cameraSchedule([]int64{10, 10, 10}, []int64{4, 4, 4, 4})
	// Each seven seconds contribute 46 events and 10*(3+2+1)+4*(4+3+2+1)
	// event-seconds. The first shutter also takes six old events aged 9+3*6.
	const cycles int64 = 142857142857142
	checkCamera(t, state, steps, 7*cycles, []int64{
		7 + 2*cycles, 0, 0, 16, 90 + 46*cycles, 237 + 100*cycles,
	})
	// Six more seconds capture 30 and leave 4*(3+2+1) event-seconds pending.
	checkCamera(t, state, steps, 1_000_000_000_000_000, []int64{
		8 + 2*cycles, 12, 24, 30, 120 + 46*cycles, 297 + 100*cycles,
	})
}
