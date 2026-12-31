package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

func literalVisits(pages, counts []Row) *big.Int {
	total := new(big.Int)
	var lines, links, product big.Int
	for _, page := range pages {
		for _, degree := range counts {
			if degree[0] == page[0] {
				product.Mul(lines.SetInt64(page[3]), links.SetInt64(degree[3]))
				total.Add(total, &product)
			}
		}
	}
	return total
}

func checkVisits(t *testing.T, pages, counts []Row, want *big.Int) {
	t.Helper()
	got := Solve(pages, counts)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("got %v, want %v for lengths %d and %d", got, want, len(pages), len(counts))
	}
}

func TestVisitRows(t *testing.T) {
	rng := rand.New(rand.NewSource(399083))
	keys := []int64{-1000000, -90001, -1, 0, 0, 1, 54119, 1000000}
	measures := []int64{-1000000, -1000000, -19, -1, 0, 0, 2, 701, 1000000}
	for trial := 0; trial < 360; trial++ {
		n, m := 1+rng.Intn(12), 1+rng.Intn(12)
		mode := trial % 10
		switch mode {
		case 0:
			n = 0
		case 1:
			m = 0
		case 3, 4, 5, 8:
			m = n
		}
		pages, counts := make([]Row, n), make([]Row, m)
		for side, rows := range [][]Row{pages, counts} {
			for i := range rows {
				id := keys[rng.Intn(len(keys))]
				switch mode {
				case 2:
					id = -1000000
				case 3, 8:
					id = int64(i - 8)
				case 4:
					id = int64(30000 - 37*i)
				case 6:
					id = int64(rng.Intn(5) - 2)
				case 9:
					id = int64(2*i + side)
				}
				rows[i] = Row{id, int64(rng.Intn(2000001) - 1000000), int64(rng.Intn(2000001) - 1000000), measures[rng.Intn(len(measures))]}
			}
		}
		if mode == 5 {
			copy(counts, pages)
		}
		if mode == 8 && n >= 2 {
			// An aligned prefix cannot justify ignoring a duplicate at the end.
			counts[n-1][0] = counts[n-2][0]
		}
		savedPages := append([]Row(nil), pages...)
		savedCounts := append([]Row(nil), counts...)
		want := literalVisits(pages, counts)
		checkVisits(t, pages, counts, want)
		for i := range pages {
			if pages[i] != savedPages[i] {
				t.Fatalf("pages changed on trial %d", trial)
			}
		}
		for i := range counts {
			if counts[i] != savedCounts[i] {
				t.Fatalf("counts changed on trial %d", trial)
			}
		}
	}
}

func TestVisitBoundaries(t *testing.T) {
	a, b := Solve(nil, nil), Solve(nil, []Row{{0, 1, -1, 3}})
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("expected fresh zero results")
	}
	a.SetInt64(42)
	if b.Sign() != 0 {
		t.Fatal("empty results share mutable state")
	}
	pages := []Row{{-4, 3, 9, 8}, {-4, 0, 5, -2}, {5, 2, 3, 7}, {-4, 0, 5, -2}}
	counts := []Row{{-4, 0, 1, -7}, {-4, 3, 1, 2}, {9, 2, 3, 6}}
	checkVisits(t, pages, counts, big.NewInt(-20))
	checkVisits(t, pages, append([]Row(nil), pages...), big.NewInt(65))
}

func TestVisitLargeProducts(t *testing.T) {
	// All 4096 squared pairs match, including duplicate records.
	pages := make([]Row, 4096)
	counts := make([]Row, 4096)
	for i := range pages {
		pages[i] = Row{-17, 23, 41, -1000000}
		counts[i] = Row{-17, -11, 8, 1000000}
	}
	want := new(big.Int).Mul(big.NewInt(4096*4096), big.NewInt(-1000000000000))
	checkVisits(t, pages, counts, want)

	// Two complete positive batches exceed signed 64 bits in total.
	// Opposite probes cancel them, leaving one independent contribution.
	const half = 4600
	counts = make([]Row, 2*half+1)
	for _, other := range []int64{-16, 1000000} {
		pages[4095] = Row{other, 0, 0, 7}
		for i := 0; i < half; i++ {
			counts[i] = Row{-17, 0, 0, -1000000}
			counts[i+half] = Row{-17, 0, 0, 1000000}
		}
		counts[2*half] = Row{other, 0, 0, -3}
		checkVisits(t, pages, counts, big.NewInt(-21))

		// Both halves now contribute with the same sign.
		for i := half; i < 2*half; i++ {
			counts[i][3] = -1000000
		}
		large := new(big.Int).Mul(big.NewInt(4095*2*half), big.NewInt(1000000000000))
		checkVisits(t, pages, counts, large.Sub(large, big.NewInt(21)))
	}
}
