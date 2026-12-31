package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Construct schedules with the same billing weeks and coefficient layout
// as the application. Route lengths and contract terms vary independently.
func vanPlan(km [8]int64, wr, tr, wf, tf int64) [][][]int64 {
	plan := make([][][]int64, 8)
	for i, distance := range km {
		var w, tyre, fee int64
		meter := []int64{1, 0, 0, 0, 0, distance}
		workshop := []int64{0, 1, 0, 0, 0, 0}
		tyres := []int64{0, 0, 1, 0, 0, 0}
		switch i + 1 {
		case 3, 7:
			tyre, fee, tyres = tr, tf, meter
		case 5:
			w, fee, workshop = wr, wf, meter
		}
		rate := w + tyre
		fixed := fee + rate*distance
		plan[i] = [][]int64{
			meter, workshop, tyres,
			{rate, -w, -tyre, 1, 0, fixed},
			{-rate, w, tyre, 0, 1, (wr+tr+2)*distance - fixed},
		}
	}
	return plan
}

func vanLiteral(state []int64, schedule [][][]int64, ticks int64) []int64 {
	current := slices.Clone(state)
	next := make([]int64, len(state))
	for i := int64(0); i < ticks; i++ {
		for j, row := range schedule[i%8] {
			next[j] = row[len(state)]
			for k, value := range current {
				next[j] += row[k] * value
			}
		}
		current, next = next, current
	}
	return current
}

func checkVan(t *testing.T, state []int64, plan [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	initial := slices.Clone(state)
	snapshot := make([][][]int64, len(plan))
	for i, week := range plan {
		for _, row := range week {
			snapshot[i] = append(snapshot[i], slices.Clone(row))
		}
	}
	got := Advance(state, plan, ticks)
	if !slices.Equal(state, initial) {
		t.Fatalf("input state changed after %d weeks", ticks)
	}
	for i, week := range snapshot {
		if len(plan[i]) != len(week) {
			t.Fatalf("row count changed in week %d", i+1)
		}
		for j, row := range week {
			if !slices.Equal(row, plan[i][j]) {
				t.Fatalf("input changed at week %d row %d", i+1, j)
			}
		}
	}
	if len(got) != len(want) {
		t.Fatalf("after %d weeks got %d fields, want %d", ticks, len(got), len(want))
	}
	for i, value := range got {
		if value == nil || value.Cmp(want[i]) != 0 {
			t.Fatalf("after %d weeks field %d got %v, want %v", ticks, i, value, want[i])
		}
	}
}

func TestVanRoutes(t *testing.T) {
	for _, run := range []struct {
		state []int64
		plan  [][][]int64
	}{
		{
			[]int64{40_000, 35_850, 38_150, 100_000, 30_000},
			vanPlan([8]int64{950, 1170, 820, 1290, 690, 1110, 860, 1260}, 7, 3, 8500, 3000),
		},
		{
			[]int64{167_415, 165_265, 166_965, 543_212, 89_000},
			vanPlan([8]int64{958, 1340, 901, 1300, 714, 1278, 984, 1360}, 3, 1, 4500, 1000),
		},
		{
			[]int64{120_000, 116_150, 118_644, 395_702, 70_001},
			vanPlan([8]int64{1063, 1313, 827, 1344, 800, 1128, 988, 1270}, 5, 2, 6141, 1587),
		},
	} {
		for ticks := int64(0); ticks <= 32; ticks++ {
			want := make([]*big.Int, 5)
			for i, value := range vanLiteral(run.state, run.plan, ticks) {
				want[i] = big.NewInt(value)
			}
			checkVan(t, run.state, run.plan, ticks, want)
		}
		// After one full route both billing references have been reset.
		// At any fixed phase the difference over another route is stable.
		for _, cycles := range []int64{1 << 46, (1 << 46) + 1, 1_000_000_000_000_000/8 - 1} {
			for phase := int64(0); phase < 8; phase++ {
				first := vanLiteral(run.state, run.plan, 8+phase)
				second := vanLiteral(run.state, run.plan, 16+phase)
				want := make([]*big.Int, len(first))
				for i, value := range first {
					increment := big.NewInt(second[i] - value)
					want[i] = new(big.Int).Mul(increment, big.NewInt(cycles-1))
					want[i].Add(want[i], big.NewInt(value))
				}
				checkVan(t, run.state, run.plan, 8*cycles+phase, want)
			}
		}
	}
}

func TestVanMaximumDistanceAndRates(t *testing.T) {
	state := []int64{100_000, 97_000, 99_000, 200_000, 50_000}
	plan := vanPlan([8]int64{1130, 1350, 1000, 1470, 870, 1290, 1040, 1440}, 7, 3, 8500, 3000)
	// The first route bills 103690 cents. Each later route bills 110400,
	// and every route deposits 115080. The last workshop and tyre readings
	// trail the final odometer by 3770 and 1440 kilometres respectively.
	want := []*big.Int{
		big.NewInt(1_198_750_000_000_100_000),
		big.NewInt(1_198_750_000_000_096_230),
		big.NewInt(1_198_750_000_000_098_560),
		new(big.Int).SetUint64(13_800_000_000_000_193_290),
		big.NewInt(585_000_000_000_056_710),
	}
	checkVan(t, state, plan, 1_000_000_000_000_000, want)
}
