package expert

import (
	"slices"
	"testing"
)

func warehousePlan(volume, extra int64, noise [7]int64) ([]int64, [][][]int64) {
	orders := [7]int64{3, 3, 2, 4, 4, 2, 1}
	for i := range orders {
		orders[i] = orders[i]*volume + noise[i]
	}
	deliveries := [7]int64{
		0, orders[2] + orders[3], 0, orders[4] + orders[5] + orders[6],
		0, 0, orders[0] + orders[1],
	}
	state := []int64{deliveries[6], 2*volume + extra, orders[6], 0, 0, 0}
	schedule := make([][][]int64, 7)
	for i, picked := range orders {
		arriving := deliveries[i]
		schedule[i] = [][]int64{
			{0, 0, 0, 0, 0, 0, arriving},
			{1, 1, 0, 0, 0, 0, -picked},
			{0, 0, 0, 0, 0, 0, picked},
			{0, 0, 0, 1, 0, 0, arriving},
			{0, 0, 1, 0, 1, 0, 0},
			{1, 1, 0, 0, 0, 1, arriving},
		}
	}
	return state, schedule
}

// Use every matrix entry and the previous snapshot for each short step.
func warehouseLiteral(state []int64, schedule [][][]int64, days int) [6]int64 {
	var values [6]int64
	copy(values[:], state)
	for day := 0; day < days; day++ {
		previous := values
		for i, row := range schedule[day%len(schedule)] {
			sum := row[6]
			for j, x := range previous {
				sum += row[j] * x
			}
			values[i] = sum
		}
	}
	return values
}

func requireWarehouse(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want [6]int64) {
	t.Helper()
	original := slices.Clone(state)
	frozen := make([][][]int64, len(schedule))
	for i, step := range schedule {
		frozen[i] = make([][]int64, len(step))
		for j, row := range step {
			frozen[i][j] = slices.Clone(row)
		}
	}
	got := Advance(state, schedule, ticks)
	if len(got) != len(want) {
		t.Fatalf("ticks %d returned %d fields", ticks, len(got))
	}
	for i, v := range want {
		if got[i] == nil || !got[i].IsInt64() || got[i].Int64() != v {
			t.Fatalf("ticks %d field %d got %v want %d", ticks, i, got[i], v)
		}
	}
	if !slices.Equal(original, state) {
		t.Fatal("state was modified")
	}
	for i, step := range schedule {
		if len(step) != len(frozen[i]) {
			t.Fatalf("day %d changed row count", i)
		}
		for j, row := range step {
			if !slices.Equal(row, frozen[i][j]) {
				t.Fatalf("day %d row %d was modified", i, j)
			}
		}
	}
}

func TestWarehouseDays(t *testing.T) {
	for _, test := range []struct {
		volume, extra int64
		noise         [7]int64
	}{
		{20, 0, [7]int64{}},
		{83, 31, [7]int64{15, 15, 15, 15, 15, 15, 15}},
		{45, 13, [7]int64{0, 15, 1, 7, 14, 13, 6}},
		{62, 1, [7]int64{11, 3, 0, 14, 2, 0, 15}},
	} {
		state, schedule := warehousePlan(test.volume, test.extra, test.noise)
		for days := 0; days <= 35; days++ {
			requireWarehouse(t, state, schedule, int64(days), warehouseLiteral(state, schedule, days))
		}

		// Obtain each counter's increment from one literal week. Add the
		// independent prefix for each of the seven possible final weekdays.
		week := warehouseLiteral(state, schedule, 7)
		if !slices.Equal(week[:3], state[:3]) {
			t.Fatal("opening inventory does not repeat")
		}
		const weeks int64 = 1_000_000_000_000_000 / 7
		for days := 0; days < 7; days++ {
			want := warehouseLiteral(state, schedule, days)
			for i := 3; i < len(want); i++ {
				want[i] += weeks * (week[i] - state[i])
			}
			requireWarehouse(t, state, schedule, 7*weeks+int64(days), want)
		}
	}
}

func TestWarehouseHandLedger(t *testing.T) {
	// For the minimum loads, the daily closing counts are
	// 160, 220, 160, 260, 180, 100, 180. The first six total 1080.
	// Deliveries and departures total 380 each for a full week.
	// The Saturday close excludes the 120 arriving and 40 leaving Sunday.
	state, schedule := warehousePlan(20, 0, [7]int64{})
	const days int64 = 1_000_000_000_000_000
	const weeks = (days - 6) / 7
	want := [6]int64{0, 60, 40, 380*weeks + 260, 380*weeks + 340, 1260*weeks + 1080}
	requireWarehouse(t, state, schedule, days, want)
}
