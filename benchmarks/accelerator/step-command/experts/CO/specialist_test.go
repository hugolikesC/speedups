package expert

import (
	"math/big"
	"slices"
	"testing"
)

func playback(frameTicks, refreshTicks, delay, cycles int64, holds []int64) ([]int64, [][][]int64) {
	frame := cycles * int64(len(holds))
	var refresh int64
	schedule := make([][][]int64, len(holds))
	for i, hold := range holds {
		refresh += cycles * hold
		schedule[i] = [][]int64{
			{1, 0, 0, 0, 1},
			{0, 1, 0, 0, hold},
			{frameTicks, 0, 0, 0, frameTicks + delay},
			{0, refreshTicks, -1, 1, 0},
		}
	}
	return []int64{frame, refresh, frame*frameTicks + delay, 0}, schedule
}

// The small walks evaluate the supplied matrix rows using the old state.
func literal(state []int64, schedule [][][]int64, ticks int64) []int64 {
	x := slices.Clone(state)
	y := make([]int64, len(x))
	for k := int64(0); k < ticks; k++ {
		for i, row := range schedule[k%int64(len(schedule))] {
			total := row[len(x)]
			for j, value := range x {
				total += row[j] * value
			}
			y[i] = total
		}
		x, y = y, x
	}
	return x
}

func expect(t *testing.T, got []*big.Int, want []int64, ticks int64) {
	t.Helper()
	if len(got) != len(want) {
		t.Fatalf("ticks %d returned %d fields", ticks, len(got))
	}
	for i, v := range got {
		if v == nil || v.Cmp(big.NewInt(want[i])) != 0 {
			t.Fatalf("ticks %d field %d got %v want %d", ticks, i, v, want[i])
		}
	}
}

func TestPlayback(t *testing.T) {
	profiles := []struct {
		frame, refresh int64
		holds          []int64
	}{
		{3750, 1500, []int64{2, 3}},
		{3600, 1500, []int64{2, 3, 2, 2, 3}},
		{3750, 1000, []int64{4, 3, 4, 4}},
		{3000, 1200, []int64{3, 2}},
	}
	for _, profile := range profiles {
		holds := slices.Clone(profile.holds)
		for direction := 0; direction < 2; direction++ {
			for _, start := range [][2]int64{{1, 0}, {32, -5760}, {13, 5670}, {17, 90}} {
				state, steps := playback(profile.frame, profile.refresh, start[1], start[0], holds)
				initial, original := playback(profile.frame, profile.refresh, start[1], start[0], holds)
				zero := Advance(state, steps, 0)
				for ticks := int64(0); ticks <= 4*int64(len(steps))+1; ticks++ {
					want := literal(initial, original, ticks)
					expect(t, Advance(state, steps, ticks), want, ticks)
				}
				expect(t, zero, initial, 0)
				if !slices.Equal(state, initial) || len(steps) != len(original) {
					t.Fatal("state or schedule changed")
				}
				for i, step := range steps {
					if len(step) != len(original[i]) {
						t.Fatal("step length changed")
					}
					for j, row := range step {
						if !slices.Equal(row, original[i][j]) {
							t.Fatalf("input changed at step %d row %d", i, j)
						}
					}
				}
			}
			slices.Reverse(holds)
		}
	}
}

func TestLongPlayback(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	// The 24 fps profile begins with 64 frames and 160 refreshes.
	// Two frames cover five refreshes and average -6045 clock ticks of error.
	state, steps := playback(3750, 1500, 5670, 32, []int64{2, 3})
	expect(t, Advance(state, steps, horizon), []int64{
		1_000_000_000_000_064,
		2_500_000_000_000_160,
		3_750_000_000_000_245_670,
		-6_045_000_000_000_000_000,
	}, horizon)

	// For the reversed 25 fps cadence, the first five refresh offsets
	// are 0, 3, 5, 7 and 10. The errors total 30300. Stop a frame early
	// to omit the last two refreshes and the final error of 6360.
	state, steps = playback(3600, 1500, -5760, 1, []int64{3, 2, 2, 3, 2})
	expect(t, Advance(state, steps, horizon-1), []int64{
		1_000_000_000_000_004,
		2_400_000_000_000_010,
		3_600_000_000_000_008_640,
		6_059_999_999_999_993_640,
	}, horizon-1)
}
