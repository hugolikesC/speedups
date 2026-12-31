package expert

import (
	"math/big"
	"slices"
	"testing"
)

func pressRun(active int, small, wide, lanes, pitch, gap, leader int64) [][]int64 {
	rows := [][]int64{
		{1, 0, 0, 0, 0, small},
		{0, 1, 0, 0, 0, wide},
		{0, 0, 1, 0, 0, 0},
		{0, 0, 0, 1, 0, leader},
		{0, 0, 0, 0, 1, leader},
	}
	rows[active][active] = 0
	rows[2][active], rows[3][active], rows[4][active] = lanes, pitch, gap
	return rows
}

func pressSheet(order string) [][][]int64 {
	sheet := make([][][]int64, len(order))
	previous := order[len(order)-1]
	for i := range order {
		small := int64(64 + (37*i+19)%256)
		wide := int64(24 + (29*i+7)%128)
		leader := int64(40 + (11*i)%64)
		if order[i] != previous {
			leader = int64(300 + (139*i)%1024)
		}
		if order[i] == 'S' {
			sheet[i] = pressRun(0, small, wide, 4, 36, 3, leader)
		} else {
			sheet[i] = pressRun(1, small, wide, 2, 78, 4, leader)
		}
		previous = order[i]
	}
	return sheet
}

func checkPress(t *testing.T, ticks int64, got, want []*big.Int) {
	t.Helper()
	if len(got) != len(want) {
		t.Fatalf("tick %d returned %d fields", ticks, len(got))
	}
	for i, v := range got {
		if v == nil || v.Cmp(want[i]) != 0 {
			t.Fatalf("tick %d field %d got %v, want %v", ticks, i, v, want[i])
		}
	}
}

func TestAllPressPhases(t *testing.T) {
	orders := []string{"SW", "SSW", "WSSW", "SSWSW", "SWSWWS", "WWSSWSW", "SWWSWSWW", "SSWSWWSSWW"}
	for _, order := range orders {
		t.Run(order, func(t *testing.T) {
			// The opening totals include 120 small and 63 wide repeats.
			initial := []int64{234, 105, 606, 10084, 1462}
			start := slices.Clone(initial)
			sheet, original := pressSheet(order), pressSheet(order)
			current := slices.Clone(initial)
			for tick := 0; tick <= 64; tick++ {
				want := make([]*big.Int, len(current))
				for i, v := range current {
					want[i] = big.NewInt(v)
				}
				checkPress(t, int64(tick), Advance(start, sheet, int64(tick)), want)
				if !slices.Equal(start, initial) {
					t.Fatal("opening counters changed")
				}
				// Literal simultaneous rows on this short horizon fit in int64.
				next := make([]int64, len(current))
				for i, row := range original[tick%len(original)] {
					next[i] = row[len(current)]
					for j, value := range current {
						next[i] += row[j] * value
					}
				}
				current = next
			}
			for i, run := range original {
				if len(sheet[i]) != len(run) {
					t.Fatal("run shape changed")
				}
				for j, row := range run {
					if !slices.Equal(sheet[i][j], row) {
						t.Fatal("schedule changed")
					}
				}
			}
		})
	}
}

func TestLongPressFeed(t *testing.T) {
	// The first pair prints 100 and 171 repeats. Each later pair
	// prints 638 and 302, with a 1323 mm alignment strip at every run.
	start := []int64{100, 20, 360, 5880, 1030}
	sheet := [][][]int64{
		pressRun(0, 319, 151, 6, 45, 5, 1323),
		pressRun(1, 319, 151, 2, 101, 6, 1323),
	}
	const near int64 = (1<<63 - 1) / 30929 / 2 * 2
	for _, ticks := range []int64{4, near - 4, near, near + 4, 1_000_000_000_000_000} {
		labels := 2216*ticks - 3130
		waste := 3824*ticks - 2446
		paper := new(big.Int).Mul(big.NewInt(ticks), big.NewInt(30929))
		paper.Sub(paper, big.NewInt(31561))
		checkPress(t, ticks, Advance(start, sheet, ticks), []*big.Int{
			big.NewInt(638), big.NewInt(151), big.NewInt(labels), paper, big.NewInt(waste),
		})
		// Remove just the last wide run to check the unfinished pair.
		before := new(big.Int).Sub(paper, big.NewInt(1323+101*302))
		checkPress(t, ticks-1, Advance(start, sheet, ticks-1), []*big.Int{
			big.NewInt(319), big.NewInt(302), big.NewInt(labels - 2*302),
			before, big.NewInt(waste - 1323 - 6*302),
		})
	}
}
