package expert

import (
	"math/big"
	"slices"
	"testing"
)

func shift(incoming, age, assembly, inspection, setup int64) [][]int64 {
	var a, b int64
	if assembly != 0 {
		a = 1
	}
	if inspection != 0 {
		b = 1
	}
	return [][]int64{
		{1 - a, 0, 0, 0, 0, 0, 0, incoming},
		{a, 1 - b, 0, 0, 0, 0, 0, 0},
		{1 - a, 0, 1 - a, 0, 0, 0, 0, age},
		{a, 1 - b, a, 1 - b, 0, 0, 0, 0},
		{0, b, 0, 0, 1, 0, 0, 0},
		{0, b, 0, b, 0, 1, 0, 0},
		{assembly, inspection, 0, 0, 0, 0, 1, setup},
	}
}

func fixture(period, stopA, stopI int) ([]int64, [][][]int64) {
	a := int64(12 + stopA%7)
	b := int64(6 + stopI%4)
	opening := []int64{7, 8, 11, 21, 20, 72, 28*a + 20*b}
	roster := make([][][]int64, period)
	for i := range roster {
		count := int64(5 + (i+stopA)%6)
		age := count + int64(i+stopI)%(count+1)
		switch i {
		case stopA:
			roster[i] = shift(count, age, 0, b, 360)
		case stopI:
			roster[i] = shift(count, age, a, 0, 300)
		default:
			roster[i] = shift(count, age, a, b, 0)
		}
	}
	return opening, roster
}

// Use all seven affine rows with each right side reading the previous day.
func literal(initial []int64, days [][][]int64, ticks int64) []int64 {
	x := slices.Clone(initial)
	y := make([]int64, len(x))
	for i := int64(0); i < ticks; i++ {
		for j, row := range days[i%int64(len(days))] {
			sum := row[len(x)]
			for k, v := range x {
				sum += row[k] * v
			}
			y[j] = sum
		}
		x, y = y, x
	}
	return x
}

func expect(t *testing.T, got []*big.Int, want []int64, ticks int64) {
	t.Helper()
	if len(got) != len(want) {
		t.Fatalf("unexpected field count %d", len(got))
	}
	for i, v := range got {
		if v == nil || v.Cmp(big.NewInt(want[i])) != 0 {
			t.Fatalf("tick %d field %d got %v want %d", ticks, i, v, want[i])
		}
	}
}

func TestChangeoverPositions(t *testing.T) {
	for p := 5; p <= 9; p++ {
		for a := 0; a < p; a++ {
			for gap := 2; gap <= p-2; gap++ {
				b := (a + gap) % p
				state, roster := fixture(p, a, b)
				initial, original := fixture(p, a, b)
				first := Advance(state, roster, 0)
				for ticks := int64(0); ticks <= int64(3*p+4); ticks++ {
					want := literal(initial, original, ticks)
					expect(t, Advance(state, roster, ticks), want, ticks)
				}
				expect(t, first, initial, 0)
				if !slices.Equal(state, initial) || len(roster) != len(original) {
					t.Fatal("opening balances or schedule changed")
				}
				for i, day := range roster {
					if len(day) != len(original[i]) {
						t.Fatal("day shape changed")
					}
					for j, row := range day {
						if !slices.Equal(row, original[i][j]) {
							t.Fatalf("day %d row %d changed", i, j)
						}
					}
				}
			}
		}
	}
}

func TestLongRosters(t *testing.T) {
	// Eight trays arrive daily. The first closure holds eight kits,
	// the second holds sixteen trays for inspection. A roster releases
	// 40 trays with 60 incoming tray-days, 80 service days and 24 waits.
	work := shift(8, 12, 15, 8, 0)
	days := [][][]int64{work, shift(8, 12, 0, 8, 180), work, shift(8, 12, 15, 0, 150), work}
	steady := []int64{8, 8, 12, 20, 20, 70, 580}
	const horizon int64 = 1_000_000_000_000_000
	const cycles = horizon / 5
	// Labor is 40*(15+8) plus 330 minutes of setup per roster.
	expect(t, Advance(steady, days, horizon), []int64{
		8, 8, 12, 20, 20 + 40*cycles, 70 + 164*cycles, 580 + 1250*cycles,
	}, horizon)

	// After four days the final inspection has yet to release 24 trays.
	const complete = cycles - 1
	expect(t, Advance(steady, days, horizon-1), []int64{
		8, 24, 12, 84, 36 + 40*complete, 126 + 164*complete, 1518 + 1250*complete,
	}, horizon-1)

	// Relative to steady, two extra queued trays and three fewer kits
	// shift releases by -1. Their lead time difference is (5+2)+(-2-6).
	// The labor difference includes 30 extra opening minutes.
	uneven := []int64{5, 10, 10, 25, 20, 70, 610}
	expect(t, Advance(uneven, days, horizon), []int64{
		8, 8, 12, 20, 19 + 40*cycles, 69 + 164*cycles, 557 + 1250*cycles,
	}, horizon)
}
