package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Three synthetic fixtures use the application layout, including the
// incoming weekend backlog and the Sunday addition to active feeds.
func archiveFixture(mode int) ([]int64, [][][]int64) {
	prior, added, oldest := int64(137), int64(3), int64(141200)
	rates := [7]int64{41, 13, 39, 26, 37, 4, 11}
	batches := [7]int64{905, 224, 886, 439, 207, 65, 131}
	switch mode {
	case 1:
		prior, added, oldest = 40, 1, 100000
		rates = [7]int64{12, 12, 12, 12, 12, 3, 3}
		batches = [7]int64{100, 100, 100, 100, 100, 20, 20}
	case 2:
		prior, added, oldest = 240, 6, 180000
		rates = [7]int64{48, 48, 48, 48, 48, 12, 12}
		batches = [7]int64{1200, 1200, 1200, 1200, 1200, 160, 160}
	}
	schedule := make([][][]int64, 7)
	var intake [7]int64
	for day, rate := range rates {
		batch := batches[day]
		intake[day] = prior*rate + batch
		today := make([][]int64, 7)
		for i := range today {
			today[i] = make([]int64, 8)
			today[i][i] = 1
		}
		if day == 6 {
			today[0][7] = added
		}
		if day == 0 || day == 2 || day == 4 {
			today[1] = make([]int64, 8)
			today[2] = []int64{rate, 1, 1, 0, 0, 0, 0, batch}
			today[3] = []int64{0, 0, 1, 0, 0, 0, 0, 0}
			today[4] = []int64{0, 0, 0, 1, 0, 0, 0, 0}
			today[5] = []int64{rate, 1, 1, 0, -1, 1, 0, batch}
			today[6] = []int64{rate, 1, 1, 0, 0, 0, 1, batch}
		} else {
			today[1][0], today[1][7] = rate, batch
		}
		schedule[day] = today
	}
	middle := oldest + intake[1] + intake[2]
	newest := middle + intake[3] + intake[4]
	state := []int64{prior + added, intake[5] + intake[6], newest, middle, oldest, newest + middle + oldest, 0}
	return state, schedule
}

// Direct evaluation is used only for short samples, at most 63 days.
func archiveLiteral(state []int64, schedule [][][]int64, days int) [7]int64 {
	var v [7]int64
	copy(v[:], state)
	for day := 0; day < days; day++ {
		var after [7]int64
		for i, row := range schedule[day%7] {
			sum := row[7]
			for j, value := range v {
				sum += row[j] * value
			}
			after[i] = sum
		}
		v = after
	}
	return v
}

func checkInputs(t *testing.T, mode int, state []int64, schedule [][][]int64) {
	t.Helper()
	original, rows := archiveFixture(mode)
	if !slices.Equal(original, state) {
		t.Fatal("state changed")
	}
	for day, step := range rows {
		for field, row := range step {
			if !slices.Equal(row, schedule[day][field]) {
				t.Fatalf("schedule changed at day %d field %d", day, field)
			}
		}
	}
}

func TestEveryWeekday(t *testing.T) {
	for mode := 0; mode < 3; mode++ {
		state, schedule := archiveFixture(mode)
		for day := 0; day <= 63; day++ {
			want := archiveLiteral(state, schedule, day)
			got := Advance(state, schedule, int64(day))
			if len(got) != len(want) {
				t.Fatal("wrong number of fields")
			}
			for i, value := range want {
				if got[i] == nil || got[i].Cmp(big.NewInt(value)) != 0 {
					t.Fatalf("fixture %d day %d field %d got %v want %d", mode, day, i, got[i], value)
				}
			}
		}
		checkInputs(t, mode, state, schedule)
	}
}

// After a complete week all old snapshots have been replaced. For
// each fixed weekday feeds are linear, snapshots at most quadratic and
// accumulated writes at most cubic. Interpolate from literal samples,
// using a fifth week to check the fourth difference is zero.
func differenceOracle(t *testing.T, state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	t.Helper()
	var sample [5][7]int64
	for i := range sample {
		sample[i] = archiveLiteral(state, schedule, 7*(i+1)+int(ticks%7))
	}
	result := make([]*big.Int, 7)
	for field := range result {
		var delta [5]int64
		for i := range delta {
			delta[i] = sample[i][field]
		}
		sum := big.NewInt(0)
		for order := 0; order <= 3; order++ {
			choose := new(big.Int).Binomial(ticks/7-1, int64(order))
			term := new(big.Int).Mul(choose, big.NewInt(delta[0]))
			sum = new(big.Int).Add(sum, term)
			for j := 0; j < 4-order; j++ {
				delta[j] = delta[j+1] - delta[j]
			}
		}
		if delta[0] != 0 {
			t.Fatalf("nonzero fourth difference at field %d", field)
		}
		result[field] = sum
	}
	return result
}

func TestLongArchives(t *testing.T) {
	for mode := 0; mode < 3; mode++ {
		state, schedule := archiveFixture(mode)
		for _, anchor := range []int64{700006, 700013, 1000000000000000} {
			for back := int64(0); back < 7; back++ {
				ticks := anchor - back
				want := differenceOracle(t, state, schedule, ticks)
				got := Advance(state, schedule, ticks)
				if len(got) != len(want) {
					t.Fatal("incomplete answer")
				}
				for i, value := range want {
					if got[i] == nil || got[i].Cmp(value) != 0 {
						t.Fatalf("fixture %d ticks %d field %d got %v want %v", mode, ticks, i, got[i], value)
					}
				}
			}
		}
		checkInputs(t, mode, state, schedule)
	}
}
