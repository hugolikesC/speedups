package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Each setting gives top and side exposures and the calibration count.
func cameraProgram(settings [][3]int64) [][][]int64 {
	schedule := make([][][]int64, len(settings))
	for j, s := range settings {
		step := make([][]int64, 7)
		for i := range 5 {
			step[i] = make([]int64, 8)
			step[i][(i+4)%5] = 1
		}
		step[5] = []int64{s[0], 0, 0, 0, 0, 1, 0, s[2]}
		step[6] = []int64{0, 0, s[1], 0, 0, 0, 1, s[2]}
		schedule[j] = step
	}
	return schedule
}

// Independently evaluate all seven affine rows from the old snapshot.
func literalImages(state []int64, schedule [][][]int64, ticks int64) [7]int64 {
	var current [7]int64
	copy(current[:], state)
	for tick := int64(0); tick < ticks; tick++ {
		var next [7]int64
		for i, row := range schedule[tick%int64(len(schedule))] {
			next[i] = row[7]
			for j, x := range current {
				next[i] += row[j] * x
			}
		}
		current = next
	}
	return current
}

func requireImages(t *testing.T, got []*big.Int, want [7]int64, period int, ticks int64) {
	t.Helper()
	if len(got) != len(want) {
		t.Fatalf("got %d fields, want %d", len(got), len(want))
	}
	for i, x := range got {
		if x == nil || !x.IsInt64() || x.Int64() != want[i] {
			t.Fatalf("period %d ticks %d field %d got %v want %d", period, ticks, i, x, want[i])
		}
	}
}

func TestCameraPrograms(t *testing.T) {
	programs := [][][3]int64{
		{{1, 1, 1}, {3, 1, 0}, {1, 2, 0}, {4, 5, 0}, {2, 3, 0}, {5, 2, 0}},
		{{1, 1, 1}, {2, 1, 0}, {1, 3, 0}, {2, 2, 0}, {5, 5, 0}, {4, 3, 0}},
	}
	loads := [][]int64{
		{2, 6, 10, 14, 18, 0, 0},
		{5, 9, 13, 17, 21, 0, 0},
		{3, 8, 10, 17, 20, 0, 0},
	}
	for _, settings := range programs {
		for period := 3; period <= 6; period++ {
			program := cameraProgram(settings[:period])
			for _, state := range loads {
				for ticks := int64(0); ticks <= 60; ticks++ {
					want := literalImages(state, program, ticks)
					requireImages(t, Advance(state, program, ticks), want, period, ticks)
				}
				// Both tray order and setting restart after 5*period ticks.
				// Replay just this short block and each possible remainder.
				block := int64(5 * period)
				full := literalImages(state, program, block)
				for delta := int64(0); delta < block; delta++ {
					ticks := int64(1_000_000_000_000_000) - delta
					want := literalImages(state, program, ticks%block)
					want[5] += (ticks / block) * full[5]
					want[6] += (ticks / block) * full[6]
					requireImages(t, Advance(state, program, ticks), want, period, ticks)
				}
			}
		}
	}
}

func TestHandCountedCameraTotals(t *testing.T) {
	const ticks int64 = 1_000_000_000_000_000
	state := []int64{2, 6, 10, 14, 18, 0, 0}
	program := cameraProgram([][3]int64{
		{1, 1, 1}, {3, 1, 0}, {1, 2, 0}, {4, 5, 0}, {2, 3, 0}, {5, 2, 0},
	})

	// The five-setting exposures are 3,54,14,40,12 and 11,6,4,90,42.
	const top, side = 123 * (ticks / 5), 153 * (ticks / 5)
	requireImages(t, Advance(state, program[:5], ticks),
		[7]int64{2, 6, 10, 14, 18, top, side}, 5, ticks)
	requireImages(t, Advance(state, program[:5], ticks-1),
		[7]int64{6, 10, 14, 18, 2, top - 12, side - 42}, 5, ticks-1)

	// Six settings give 805 and 705 per thirty steps. The final ten
	// steps contribute 228 and 288, including two calibration frames each.
	const blocks = ticks / 30
	requireImages(t, Advance(state, program, ticks),
		[7]int64{2, 6, 10, 14, 18, 805*blocks + 228, 705*blocks + 288}, 6, ticks)
}

func TestCameraOwnership(t *testing.T) {
	settings := [][3]int64{{1, 1, 1}, {2, 1, 0}, {1, 2, 0}, {3, 4, 0}}
	program := cameraProgram(settings)
	original := cameraProgram(settings)
	state := []int64{5, 6, 12, 17, 18, 0, 0}
	before := slices.Clone(state)
	want := literalImages(before, original, 43)
	first := Advance(state, program, 43)
	second := Advance(state, program, 0)
	requireImages(t, first, want, 4, 43)
	requireImages(t, second, [7]int64{5, 6, 12, 17, 18, 0, 0}, 4, 0)
	second[0].SetInt64(-1)
	second[5].SetInt64(-2)
	requireImages(t, second, [7]int64{-1, 6, 12, 17, 18, -2, 0}, 4, 0)
	requireImages(t, first, want, 4, 43)
	if !slices.Equal(state, before) {
		t.Fatal("initial state changed")
	}
	for i, step := range original {
		if len(program[i]) != len(step) {
			t.Fatal("schedule size changed")
		}
		for j, row := range step {
			if !slices.Equal(program[i][j], row) {
				t.Fatalf("changed step %d row %d", i, j)
			}
		}
	}
}
