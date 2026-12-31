package expert

import (
	"math/big"
	"testing"
)

// Follow the source literally, using exact arithmetic even for each pair.
func pairSum(pages, counts []Row) *big.Int {
	sum := new(big.Int)
	for _, page := range pages {
		for _, stats := range counts {
			if stats[0] == page[0] {
				pair := new(big.Int).Mul(big.NewInt(page[3]), big.NewInt(stats[2]))
				sum.Add(sum, pair)
			}
		}
	}
	return sum
}

func comparePairs(t *testing.T, pages, counts []Row) {
	t.Helper()
	first := append([]Row(nil), pages...)
	second := append([]Row(nil), counts...)
	want := pairSum(pages, counts)
	got := Solve(pages, counts)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("pages %v counts %v got %v want %v", pages, counts, got, want)
	}
	for i, row := range first {
		if pages[i] != row {
			t.Fatalf("page %d changed", i)
		}
	}
	for i, row := range second {
		if counts[i] != row {
			t.Fatalf("count %d changed", i)
		}
	}
}

func sampleRows(n, mode, seed int) []Row {
	weights := [...]int64{1000000, -1, 0, -1000000, 5, -89, 44, 8361, 999999}
	keys := [...]int64{-1000000, 1000000, -3, -1000000, 0, 1000000, 16}
	rows := make([]Row, n)
	for i := range rows {
		var id int64
		switch mode {
		case 0:
			id = -1000000
		case 1:
			id = int64(i*12345) - 1000000
		case 2:
			id = 1000000 - int64(i*56789)
		case 3:
			id = int64((i*7+seed)%5 - 2)
		case 4:
			id = keys[(i*3+seed)%len(keys)]
		case 5:
			id = int64(i*2 - 10)
		case 6:
			id = int64(3*i - 8)
			if i == n-1 && n > 1 {
				id -= 3
			}
		}
		rows[i] = Row{id, int64(i - seed), weights[(i+seed)%len(weights)], weights[(4*i+seed+1)%len(weights)]}
	}
	return rows
}

func TestSmallTables(t *testing.T) {
	for mode := 0; mode < 7; mode++ {
		for n := 0; n <= 17; n++ {
			pages := sampleRows(n, mode, 2*n+1)
			for m := 0; m <= 17; m++ {
				counts := sampleRows(m, mode, 3*m+2)
				comparePairs(t, pages, counts)
			}
			comparePairs(t, pages, pages)
			comparePairs(t, pages, append([]Row(nil), pages...))
		}
	}
}

func TestIndexBoundary(t *testing.T) {
	// Five indexed rows permit an array of ten slots. Move one key
	// across that limit, with probes on both sides of the interval.
	small := []Row{{-4, 1, -3, 7}, {2, 2, -1, 3}, {-4, 3, 8, 2}, {0, 4, 7, -11}, {5, 5, -7, 8}}
	large := []Row{{-5, 0, 4, 5}, {-4, 0, 3, 2}, {0, 0, -3, -4}, {2, 0, 5, 3}, {5, 0, -1, 7}, {6, 0, 3, 1}, {7, 0, 9, 8}}
	for hi := int64(5); hi <= 6; hi++ {
		small[4][0] = hi
		comparePairs(t, small, large)
		comparePairs(t, large, small)
	}
}

func TestLastRowChangesJoin(t *testing.T) {
	pages := sampleRows(11, 1, 3)
	counts := sampleRows(11, 1, 6)
	counts[10] = counts[3]
	comparePairs(t, pages, counts)
	pages[10] = pages[3]
	comparePairs(t, pages, counts)
	comparePairs(t, counts, pages)
	// A nonmatching key on either side of a narrow signed interval.
	pages = sampleRows(9, 3, 1)
	counts = sampleRows(12, 3, 0)
	counts[0][0], counts[1][0] = -1000000, 1000000
	comparePairs(t, pages, counts)
	comparePairs(t, counts, pages)
}

func TestIndependentZeroResults(t *testing.T) {
	a := Solve(nil, nil)
	b := Solve([]Row{{1, 2, 3, 4}}, []Row{{0, 2, 3, 4}})
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("missing zero result")
	}
	a.SetInt64(1)
	if b.Sign() != 0 {
		t.Fatal("answers share mutable storage")
	}
}

func TestLargeSignedTotals(t *testing.T) {
	pages := make([]Row, 8192)
	counts := make([]Row, 4096)
	for i := range pages {
		pages[i] = Row{-1000000, 53, 1000000, 1000000}
	}
	for i := range counts {
		counts[i] = Row{-1000000, 0, -1000000, 1000000}
	}
	check := func(want *big.Int) {
		t.Helper()
		got := Solve(pages, counts)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("large sum got %v want %v", got, want)
		}
	}
	// Every one of 2^25 pairs contributes negative one trillion.
	check(new(big.Int).Lsh(big.NewInt(-1000000000000), 25))
	// Swapping roles uses page weights from the shorter table.
	positive := new(big.Int).Lsh(big.NewInt(1000000000000), 25)
	if got := Solve(counts, pages); got == nil || got.Cmp(positive) != 0 {
		t.Fatalf("reversed tables got %v want %v", got, positive)
	}

	// The first half alone exceeds signed 64 bits in magnitude. All but
	// one line cancels, leaving the count total for a single page.
	for i := len(pages) / 2; i < len(pages); i++ {
		pages[i][3] = -1000000
	}
	pages[len(pages)-1][3]++
	check(big.NewInt(-4096000000))
	// A distant unmatched count leaves 4095 matches per page.
	counts[0][0] = 1000000
	check(big.NewInt(-4095000000))
}
