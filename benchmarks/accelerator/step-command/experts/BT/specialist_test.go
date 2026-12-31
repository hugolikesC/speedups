package expert

import (
	"math/big"
	"slices"
	"testing"
)

func btLightingSchedule(warm, cool []int64) [][][]int64 {
	steps := make([][][]int64, len(warm))
	for i, dw := range warm {
		dc := cool[i]
		steps[i] = [][]int64{
			{1, 1, 0, 0, 0, dw},
			{0, 1, 0, 0, 0, dw},
			{0, 0, 1, 1, 0, dc},
			{0, 0, 0, 1, 0, dc},
			{250, 250, 250, 250, 1, 250 * (dw + dc)},
		}
	}
	return steps
}

// Only short test runs use this literal simultaneous matrix update.
func btLightingLiteral(state []int64, steps [][][]int64, ticks int64) []int64 {
	x := slices.Clone(state)
	for i := int64(0); i < ticks; i++ {
		next := make([]int64, len(x))
		for j, row := range steps[i%int64(len(steps))] {
			next[j] = row[len(x)]
			for k, value := range x {
				next[j] += value * row[k]
			}
		}
		x = next
	}
	return x
}

func btLightingCheck(t *testing.T, state []int64, steps [][][]int64, ticks int64, settings []int64, meter *big.Int) {
	t.Helper()
	before := slices.Clone(state)
	snapshot := make([][][]int64, len(steps))
	for i, step := range steps {
		snapshot[i] = make([][]int64, len(step))
		for j, row := range step {
			snapshot[i][j] = slices.Clone(row)
		}
	}
	result := Advance(state, steps, ticks)
	if len(result) != 5 {
		t.Fatalf("got %d fields after %d ticks", len(result), ticks)
	}
	for i, value := range result {
		if value == nil {
			t.Fatalf("nil field %d after %d ticks", i, ticks)
		}
		if i < 4 && value.Cmp(big.NewInt(settings[i])) != 0 {
			t.Fatalf("field %d after %d ticks got %v want %d", i, ticks, value, settings[i])
		}
	}
	if result[4].Cmp(meter) != 0 {
		t.Fatalf("meter after %d ticks got %v want %v", ticks, result[4], meter)
	}
	if !slices.Equal(state, before) {
		t.Fatal("changed initial settings")
	}
	for i, step := range steps {
		if len(step) != len(snapshot[i]) {
			t.Fatal("changed step shape")
		}
		for j, row := range step {
			if !slices.Equal(row, snapshot[i][j]) {
				t.Fatalf("changed step %d row %d", i, j)
			}
		}
	}
}

func TestBTFadePhases(t *testing.T) {
	fixtures := []struct {
		state, warm, cool []int64
	}{
		{[]int64{40, -4, 26, 2, 0}, []int64{10, 0, -10, 0, 0}, []int64{-5, 0, 5, 0, 0}},
		{[]int64{60, -18, 85, 15, 0}, []int64{36, 0, 0, -36, 0, 0}, []int64{-30, 0, 0, 30, 0, 0}},
		// The two banks begin at different points in their ramps.
		{[]int64{67, -9, 30, -6, 0}, []int64{0, 0, 21, 0, 0, -21, 0}, []int64{0, 14, 0, 0, -14, 0, 0}},
		{[]int64{42, -4, 95, 20, 0}, []int64{16, 0, -16, 0, 0, 0, 0, 0}, []int64{-32, 0, 0, 0, 0, 32, 0, 0}},
		{[]int64{50, -20, 112, 20, 0}, []int64{36, 0, 0, 0, 0, -36, 0, 0, 0}, []int64{-36, 0, 0, 0, 0, 36, 0, 0, 0}},
		// Both banks reach their maximum together at the fifth tick.
		{[]int64{60, -30, 40, -25, 0}, []int64{60, 0, 0, 0, 0, -60, 0, 0, 0, 0}, []int64{50, 0, 0, 0, 0, -50, 0, 0, 0, 0}},
	}
	for _, f := range fixtures {
		steps := btLightingSchedule(f.warm, f.cool)
		for k := int64(0); k <= int64(4*len(steps)+1); k++ {
			want := btLightingLiteral(f.state, steps, k)
			btLightingCheck(t, f.state, steps, k, want[:4], big.NewInt(want[4]))
		}
	}
}

func TestBTLongFades(t *testing.T) {
	const h int64 = 1000000000000000
	// Held powers 69, 72, 70, 68, 66 W give 86250 mJ per period.
	five := btLightingSchedule([]int64{10, 0, -10, 0, 0}, []int64{-5, 0, 5, 0, 0})
	initial := []int64{40, -4, 26, 2, 0}
	full := new(big.Int).Mul(big.NewInt(86250), big.NewInt(h/5))
	btLightingCheck(t, initial, five, h, initial[:4], full)
	less := new(big.Int).Sub(full, big.NewInt(16500))
	btLightingCheck(t, initial, five, h-1, []int64{44, -4, 24, 2}, less)

	// Held powers 148,151,154,151,148,145 W give an average of 37375 mJ.
	// The first four ticks add six watt-ticks above four mean ticks.
	six := btLightingSchedule([]int64{36, 0, 0, -36, 0, 0}, []int64{-30, 0, 0, 30, 0, 0})
	total := new(big.Int).Mul(big.NewInt(37375), big.NewInt(h))
	total.Add(total, big.NewInt(1500))
	btLightingCheck(t, []int64{60, -18, 85, 15, 0}, six, h, []int64{96, -18, 55, 15}, total)
}

func TestBTFadeMeterBoundaries(t *testing.T) {
	// Opposite ramps hold total power at 162 W independent of phase.
	state := []int64{50, -20, 112, 20, 0}
	steps := btLightingSchedule([]int64{36, 0, 0, 0, 0, -36, 0, 0, 0},
		[]int64{-36, 0, 0, 0, 0, 36, 0, 0, 0})
	const guard int64 = ((1 << 63) - 1 - 1000000) / 93750
	const last int64 = ((1 << 63) - 1) / 40500
	for _, ticks := range []int64{guard - 1, guard, guard + 1, last, last + 1, 1000000000000000} {
		pose := btLightingLiteral(state, steps, ticks%9)
		energy := new(big.Int).Mul(big.NewInt(40500), big.NewInt(ticks))
		btLightingCheck(t, state, steps, ticks, pose[:4], energy)
	}
}
