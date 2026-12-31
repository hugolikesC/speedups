package expert

import (
	"math/big"
	"slices"
	"testing"
)

// cartonSchedule spells out the physical shifts, independently of Advance.
func cartonSchedule(a, b, c, early, late, overnight int64) [][][]int64 {
	delivery := a + b + c
	return [][][]int64{
		{
			{1, 0, 0, 0, 0, 0, delivery - a},
			{0, 0, 0, 0, 0, 0, a},
			{0, -1, 1, 0, 0, 0, delivery + early},
			{0, 1, 0, 1, 0, 0, -early},
			{0, 0, 0, 0, 1, 0, 0},
			{0, 0, 0, 0, 0, 1, 0},
		},
		{
			{1, 0, 0, 0, 0, 0, -b},
			{0, 0, 0, 0, 0, 0, b},
			{0, -1, 1, 0, 0, 0, late},
			{0, 1, 0, 0, 0, 0, -late},
			{0, 0, 0, 1, 1, 0, 0},
			{0, 0, 0, 0, 0, 1, 0},
		},
		{
			{1, 0, 0, 0, 0, 0, -c},
			{0, 0, 0, 0, 0, 0, c},
			{1, 0, 0, 0, 0, 0, 0},
			{0, 1, 0, 1, 0, 0, -overnight},
			{0, 0, 0, 0, 1, 0, 0},
			{-1, -1, 1, 0, 0, 1, overnight},
		},
	}
}

func example(seed int64) ([]int64, [][][]int64) {
	// The generator draws only bits 16 through 30. Higher bits never
	// affect those draws, and reducing here keeps the product in range.
	const mask int64 = (1 << 31) - 1
	seed &= mask
	draw := func(bits uint) int64 {
		seed = (1664525*seed + 1013904223) & mask
		return (seed >> 16) & ((1 << bits) - 1)
	}
	rack := 400 + draw(9)
	staged := 1440 + draw(9)
	ledger := rack + staged + draw(2)
	dock := 1800 + draw(10)
	shipped := 12000 + draw(15)
	losses := 20 + draw(6)
	a, b, c := 1600+draw(9), 1100+draw(9), 1440+draw(9)
	early, late, overnight := 1+draw(3), 1+draw(3), 1+draw(3)
	return []int64{rack, staged, ledger, dock, shipped, losses},
		cartonSchedule(a, b, c, early, late, overnight)
}

func literalCartons(state []int64, schedule [][][]int64, ticks int64) []int64 {
	x, y := slices.Clone(state), make([]int64, len(state))
	for k := int64(0); k < ticks; k++ {
		for i, row := range schedule[k%int64(len(schedule))] {
			total := row[len(x)]
			for j, entry := range x {
				total += row[j] * entry
			}
			y[i] = total
		}
		x, y = y, x
	}
	return x
}

func requireCartons(t *testing.T, got []*big.Int, want []int64, ticks int64) {
	t.Helper()
	if len(got) != len(want) {
		t.Fatalf("wrong field count at %d shifts", ticks)
	}
	for i, value := range got {
		if value == nil || !value.IsInt64() || value.Int64() != want[i] {
			t.Fatalf("field %d at %d shifts is %v, want %d", i, ticks, value, want[i])
		}
		for _, previous := range got[:i] {
			if previous == value {
				t.Fatal("two result fields share a receiver")
			}
		}
	}
}

func TestLiteralCartonShifts(t *testing.T) {
	for seed := int64(-5); seed < 27; seed++ {
		state, steps := example(seed)
		original, reference := example(seed)
		for _, n := range []int64{0, 1, 2, 3, 4, 5, 6, 7, 8, 17, 24, 37, 59, 60, 61, 100} {
			want := literalCartons(original, reference, n)
			got := Advance(state, steps, n)
			requireCartons(t, got, want, n)
			if !slices.Equal(state, original) {
				t.Fatal("state changed")
			}
			for i, step := range reference {
				for j, row := range step {
					if !slices.Equal(steps[i][j], row) {
						t.Fatal("schedule changed")
					}
				}
			}
		}
	}
}

func TestConservedCartonTotals(t *testing.T) {
	// Ledger + dock + shipped + losses changes only by the morning
	// delivery. Recover shipments from that invariant.
	state := []int64{600, 1500, 2103, 2000, 12000, 20}
	steps := cartonSchedule(1700, 1200, 1600, 3, 5, 2)
	const horizon int64 = 1_000_000_000_000_000
	const days = horizon / 3
	const opening int64 = 2103 + 2000 + 12000 + 20
	for _, tc := range []struct {
		n, deliveries, counts      int64
		rack, staged, ledger, dock int64
	}{
		{horizon - 2, days, days - 1, 2200, 1200, 3408, 1695},
		{horizon - 1, days, days, 600, 1600, 2200, 2893},
		{horizon, days + 1, days, 3400, 1700, 5103, 4490},
	} {
		losses := 20 + 3 + 10*tc.counts
		shipped := opening + 4500*tc.deliveries - tc.ledger - tc.dock - losses
		want := []int64{tc.rack, tc.staged, tc.ledger, tc.dock, shipped, losses}
		requireCartons(t, Advance(state, steps, tc.n), want, tc.n)
	}
}

func TestMaximumCartonVolume(t *testing.T) {
	const days int64 = 333_333_333_333_333
	state := []int64{911, 1951, 2865, 2823, 44767, 83}
	for _, damage := range []int64{1, 8} {
		steps := cartonSchedule(2111, 1611, 1951, damage, damage, damage)
		closing := 3722 - 2*damage
		losses := 86 + 3*damage*days
		shipments := 50538 + 5673*days - 2862 - closing - losses
		want := []int64{911, 1951, 2862, closing, shipments, losses}
		requireCartons(t, Advance(state, steps, 3*days), want, 3*days)
	}
}
