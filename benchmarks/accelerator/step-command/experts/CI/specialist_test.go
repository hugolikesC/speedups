package expert

import (
	"math/big"
	"slices"
	"testing"
)

func shift(arrivals, bonded, finished int64) [][]int64 {
	change := arrivals - bonded
	return [][]int64{
		{1, 0, 0, 0, 0, 0, change},
		{0, 0, 0, 0, 0, 0, bonded},
		{0, 1, 1, 0, 0, 0, -finished},
		{0, 0, 0, 1, 0, 0, finished},
		{1, 0, 0, 0, 1, 0, change},
		{0, 1, 1, 0, 0, 1, -finished},
	}
}

func plan(base, waiting, ready, extra, lost, transfer int64) ([]int64, [][][]int64) {
	return []int64{waiting, base - 2, ready, 0, 0, 0}, [][][]int64{
		shift(base+4+extra, base-3, base-3),
		shift(base-1, base+3+transfer, base+1),
		shift(base+1, base+2-transfer, base),
		shift(base-4, base, base+4),
		shift(base, base-2, base-2-lost),
	}
}

func compareReport(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want [6]*big.Int) {
	t.Helper()
	initial := slices.Clone(state)
	var saved [5][6][7]int64
	for day, step := range schedule {
		for i, row := range step {
			copy(saved[day][i][:], row)
		}
	}
	got := Advance(state, schedule, ticks)
	if len(got) != len(want) {
		t.Fatalf("got %d fields, want %d", len(got), len(want))
	}
	for i, v := range want {
		if got[i] == nil || got[i].Cmp(v) != 0 {
			t.Fatalf("ticks %d field %d got %v, want %v", ticks, i, got[i], v)
		}
	}
	if !slices.Equal(state, initial) {
		t.Fatal("changed the opening state")
	}
	for day, step := range schedule {
		for i, row := range step {
			if !slices.Equal(row, saved[day][i][:]) {
				t.Fatal("changed the weekly plan")
			}
		}
	}
}

func TestWorkshopShort(t *testing.T) {
	for i := int64(0); i < 64; i++ {
		state, schedule := plan(12+i%8, 4+(i/2)%8, 11-i%8, i%4, (i/4)%4, i/16)
		current := [6]int64(state)
		for tick := int64(0); tick <= 36; tick++ {
			var want [6]*big.Int
			for j, v := range current {
				want[j] = big.NewInt(v)
			}
			compareReport(t, state, schedule, tick, want)
			// Small literal matrix updates, with distinct input and output.
			var next [6]int64
			for j, row := range schedule[tick%5] {
				next[j] = row[6]
				for k, v := range current {
					next[j] += v * row[k]
				}
			}
			current = next
		}
	}
}

// Count each weekday's contribution to all subsequent closing balances.
// A change on day i of week j persists for ticks-i-5*j closes.
func byWeekday(opening, ticks int64, changes [5]int64) (int64, *big.Int) {
	final := opening
	days := new(big.Int).Mul(big.NewInt(ticks), big.NewInt(opening))
	for i, change := range changes {
		first := ticks - int64(i)
		count := (first + 4) / 5
		last := first - 5*(count-1)
		final += count * change
		product := new(big.Int).Mul(big.NewInt(count), big.NewInt(first+last))
		product.Quo(product, big.NewInt(2))
		product.Mul(product, big.NewInt(change))
		days.Add(days, product)
	}
	return final, days
}

func TestWorkshopLong(t *testing.T) {
	const horizon int64 = 1000000000000000
	// Both sides of the machine arithmetic cutoff, including every
	// weekday at the largest horizon and weeks with no queue growth.
	for _, variant := range [][3]int64{{0, 0, 0}, {3, 0, 1}, {0, 3, 2}, {3, 2, 1}, {3, 3, 3}} {
		extra, lost, transfer := variant[0], variant[1], variant[2]
		state, schedule := plan(15, 6, 9, extra, lost, transfer)
		arrivals := [5]int64{7 + extra, -4 - transfer, transfer - 1, -4, 2}
		releases := [5]int64{1, -4, 3 + transfer, -2 - transfer, 2 + lost}
		batches := [5]int64{13, 12, 18 + transfer, 17 - transfer, 15}
		for _, ticks := range []int64{5000000004, 5000000005, 5000000009, horizon - 4, horizon - 3, horizon - 2, horizon - 1, horizon} {
			wait, waitDays := byWeekday(6, ticks, arrivals)
			ready, readyDays := byWeekday(9, ticks, releases)
			// Prefixes of the five daily finishing quotas for base 15.
			completed := (75-lost)*(ticks/5) + [5]int64{0, 12, 28, 43, 62}[ticks%5]
			want := [6]*big.Int{big.NewInt(wait), big.NewInt(batches[ticks%5]), big.NewInt(ready),
				big.NewInt(completed), waitDays, readyDays}
			compareReport(t, state, schedule, ticks, want)
		}
	}
}
