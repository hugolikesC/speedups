package expert

import (
	"math/big"
	"slices"
	"testing"
)

func feedSchedule(grain, premix [3]int64) [][][]int64 {
	steps := make([][][]int64, 3)
	for i := range steps {
		var meter, empty int64
		if i == 1 {
			meter = 1
		}
		if i == 2 {
			empty = 1
		}
		steps[i] = [][]int64{
			{0, 0, 0, 0, 0, 0, grain[i]},
			{1, 0, 0, 0, 0, 0, 0},
			{0, 0, 1 - meter, 0, 0, 0, premix[i]},
			{0, 0, meter, 1 - meter, 0, 0, 0},
			{0, 1, 0, meter, 1 - empty, 0, 0},
			{0, 0, 0, 0, empty, 1, 0},
		}
	}
	return steps
}

// Each gram has one destination. The opening inventory plus 120 strokes
// of deliveries is below two million grams for these schedules.
func literalFeed(state []int64, steps [][][]int64, ticks int64) []*big.Int {
	if ticks < 0 || ticks > 120 {
		panic("literal feed check requires a small horizon")
	}
	current := slices.Clone(state)
	for k := int64(0); k < ticks; k++ {
		next := make([]int64, len(current))
		for i, row := range steps[k%3] {
			next[i] = row[len(current)]
			for j, value := range current {
				next[i] += row[j] * value
			}
		}
		current = next
	}
	result := make([]*big.Int, len(current))
	for i, value := range current {
		result[i] = big.NewInt(value)
	}
	return result
}

func checkFeed(t *testing.T, state []int64, steps [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	before := slices.Clone(state)
	saved := make([][][]int64, len(steps))
	for k, step := range steps {
		saved[k] = make([][]int64, len(step))
		for i, row := range step {
			saved[k][i] = slices.Clone(row)
		}
	}
	got := Advance(state, steps, ticks)
	if len(got) != len(want) {
		t.Fatalf("wrong number of fields at %d ticks", ticks)
	}
	for i, x := range got {
		if x == nil || x.Cmp(want[i]) != 0 {
			t.Fatalf("tick %d field %d got %v, expected %v", ticks, i, x, want[i])
		}
	}
	got[0].SetInt64(-1)
	for i := 1; i < len(got); i++ {
		if got[i].Cmp(want[i]) != 0 {
			t.Fatalf("shared output storage at tick %d field %d", ticks, i)
		}
	}
	if !slices.Equal(before, state) {
		t.Fatal("changed opening state")
	}
	for k, step := range steps {
		if len(saved[k]) != len(step) {
			t.Fatal("changed gate count")
		}
		for i, row := range step {
			if !slices.Equal(saved[k][i], row) {
				t.Fatalf("changed stroke %d row %d", k, i)
			}
		}
	}
}

func TestFeedPhases(t *testing.T) {
	for _, example := range []struct {
		state         []int64
		grain, premix [3]int64
	}{
		{[]int64{7000, 7000, 160, 260, 7000, 50000}, [3]int64{7500, 7500, 7500}, [3]int64{90, 90, 90}},
		{[]int64{9047, 9047, 287, 515, 9047, 574287}, [3]int64{9802, 9802, 9802}, [3]int64{168, 168, 168}},
		{[]int64{8201, 7654, 160, 441, 8958, 117100}, [3]int64{8120, 8168, 7971}, [3]int64{145, 131, 139}},
		{[]int64{8000, 7800, 220, 355, 7100, 56000}, [3]int64{9400, 9500, 9600}, [3]int64{145, 150, 155}},
	} {
		steps := feedSchedule(example.grain, example.premix)
		for ticks := int64(0); ticks <= 120; ticks++ {
			want := literalFeed(example.state, steps, ticks)
			checkFeed(t, example.state, steps, ticks, want)
		}
	}
}

func TestFeedLongMassBalance(t *testing.T) {
	state := []int64{8000, 7800, 220, 355, 7100, 56000}
	steps := feedSchedule([3]int64{9400, 9500, 9600}, [3]int64{145, 150, 155})
	// Count all material delivered and subtract each occupied bin. At a
	// full cycle the live inventory is 29255 g out of 79475 g initially
	// present plus 28950 g delivered per cycle.
	const horizon int64 = 1000000000000000
	const lastSigned int64 = (1<<63 - 1 - (79475 - 29255)) / 28950
	live := [3][5]int64{
		{9600, 9500, 305, 450, 9400},
		{9400, 9600, 450, 450, 18900},
		{9500, 9400, 150, 450, 28950},
	}
	deliveries := [3]int64{0, 9545, 19195}
	for _, cycles := range []int64{lastSigned, lastSigned + 1, horizon/3 - 1, horizon / 3} {
		for phase, bins := range live {
			ticks := cycles*3 + int64(phase)
			if ticks > horizon {
				continue
			}
			total := new(big.Int).Mul(big.NewInt(cycles), big.NewInt(28950))
			total.Add(total, big.NewInt(79475+deliveries[phase]))
			want := make([]*big.Int, 6)
			for i, grams := range bins {
				want[i] = big.NewInt(grams)
				total.Sub(total, want[i])
			}
			want[5] = total
			if total.IsInt64() != (cycles <= lastSigned) {
				t.Fatal("unexpected signed boundary in mass balance")
			}
			checkFeed(t, state, steps, ticks, want)
		}
	}
}
