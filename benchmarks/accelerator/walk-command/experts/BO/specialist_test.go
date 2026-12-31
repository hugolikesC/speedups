package expert

import (
	"math/big"
	"slices"
	"testing"
)

const longestBO int64 = 1_000_000_000_000_000

// The reference knows nothing about runs. It walks distinct photographs,
// then uses the first two visits to any photograph to locate the cycle.
func referenceBO(next []int, cost []int64, q [2]int64) (int, *big.Int) {
	x, steps := int(q[0]), q[1]
	first := make(map[int]int)
	var path []int
	prefix := []int64{0}
	for int64(len(path)) < steps {
		if start, seen := first[x]; seen {
			length := int64(len(path) - start)
			left := steps - int64(start)
			pos := start + int(left%length)
			cycle := prefix[len(path)] - prefix[start]
			sum := new(big.Int).Mul(big.NewInt(left/length), big.NewInt(cycle))
			return path[pos], sum.Add(sum, big.NewInt(prefix[pos]))
		}
		first[x] = len(path)
		path = append(path, x)
		prefix = append(prefix, prefix[len(prefix)-1]+cost[x])
		x = next[x]
	}
	return x, big.NewInt(prefix[len(path)])
}

type galleryBO struct {
	next []int
	cost []int64
}

func (a *galleryBO) run(length, jump int, title, hold int64) {
	for i := 0; i < length; i++ {
		a.next = append(a.next, len(a.next)+1)
		if i == 0 {
			a.cost = append(a.cost, title)
		} else {
			a.cost = append(a.cost, hold)
		}
	}
	a.next[len(a.next)-1] = jump
}

func (a galleryBO) check(t *testing.T, qs [][2]int64) {
	t.Helper()
	next, cost, queries := slices.Clone(a.next), slices.Clone(a.cost), slices.Clone(qs)
	photos, sums := Solve(a.next, a.cost, qs)
	if !slices.Equal(a.next, next) || !slices.Equal(a.cost, cost) || !slices.Equal(qs, queries) {
		t.Fatal("modified a playback input")
	}
	if len(photos) != len(qs) || len(sums) != len(qs) {
		t.Fatalf("wanted %d answers, received %d photos and %d totals", len(qs), len(photos), len(sums))
	}
	seen := make(map[*big.Int]bool)
	for i, q := range qs {
		if sums[i] == nil || seen[sums[i]] {
			t.Fatalf("missing or shared result pointer at %d", i)
		}
		seen[sums[i]] = true
		photo, sum := referenceBO(next, cost, q)
		if photos[i] != photo || sums[i].Cmp(sum) != 0 {
			t.Fatalf("query %d %v gave (%d, %v), want (%d, %v)", i, q, photos[i], sums[i], photo, sum)
		}
	}
	// Distinct pointers alone would not detect shared backing words.
	for i, sum := range sums {
		sum.SetInt64(int64(i + 1))
	}
	for i, sum := range sums {
		if !sum.IsInt64() || sum.Int64() != int64(i+1) {
			t.Fatalf("result %d changed when another total was written", i)
		}
	}
}

func TestBOTruncatedAlbum(t *testing.T) {
	var a galleryBO
	a.run(1, 0, 5000, 3500)
	a.check(t, nil)
	a.check(t, [][2]int64{{0, 0}, {0, longestBO}, {0, 1}, {0, 2}, {0, 0}, {0, longestBO}})
	a.run(1, 0, 4500, 3500)
	a.check(t, [][2]int64{{1, 1}, {1, 2}, {1, longestBO}, {0, 3}, {1, 0}})
	a.cost[0] = -1_000_000
	a.check(t, [][2]int64{{0, longestBO}, {1, longestBO}, {1, 2}, {0, longestBO}})
}

func TestBOSharedEntrances(t *testing.T) {
	var a galleryBO
	a.run(12, 0, 6500, 5000)
	a.run(6, 5, 6000, 5000)
	a.run(2, 14, 2000, 5000)
	a.run(4, 14, 2500, 5000)
	a.run(1, 14, 3000, 5000)
	a.run(4, 0, 6000, 5000)
	a.run(1, 25, 3500, 5000)
	a.run(1, 30, 5500, 4000)
	for _, i := range []int{2, 4, 10, 15, 19, 28} {
		a.cost[i] += 3000
	}
	var qs [][2]int64
	for x := len(a.next) - 1; x >= 0; x-- {
		for steps := int64(0); steps <= 33; steps++ {
			qs = append(qs, [2]int64{int64(x), steps})
		}
		qs = append(qs, [2]int64{int64(x), longestBO - 17})
	}
	qs = append(qs, qs[3], qs[0], qs[3])
	a.check(t, qs)
	for i := range a.cost {
		if i%2 == 0 {
			a.cost[i] = -a.cost[i]
		}
	}
	a.check(t, qs)
}

func (a *galleryBO) largeAlbum() {
	base := len(a.next)
	a.run(462, base, 8000, 6500)
	for i := 0; i < 8; i++ {
		join := len(a.next) + 2
		a.run(12, base+461-i, 7500, 6500)
		for j := 0; j < 3; j++ {
			a.run(4, join, 2000+500*int64(j), 6500)
		}
	}
	a.run(7, base, 7500, 6500)
}

func TestBOLongRuns(t *testing.T) {
	var a galleryBO
	a.largeAlbum()
	var dense [][2]int64
	for _, x := range []int64{0, 1, 461, 462, 474, 485, 653, 654, 660} {
		for _, steps := range []int64{3, 11, 12, 15, 461, 462, 463, 924, longestBO} {
			dense = append(dense, [2]int64{x, steps})
		}
	}
	a.check(t, dense)

	// Place another album above the 16-bit range. Sparse requests extend
	// earlier suffixes, revisit a shared story and cross a full reel.
	for i := 1; i < 100; i++ {
		a.largeAlbum()
	}
	b := int64(len(a.next))
	a.largeAlbum()
	a.check(t, [][2]int64{
		{b + 658, 3}, {b + 654, 7}, {b + 654, 8}, {b + 485, longestBO},
		{b + 474, 15}, {b + 478, 477}, {b + 462, 11}, {b + 469, 464},
		{107, 10}, {3, 202}, {1, longestBO}, {b + 485, longestBO},
	})
}

func TestBOWideTotals(t *testing.T) {
	var a galleryBO
	a.run(8, 0, 8000, 9500)
	a.run(8, 3, 7500, 6500)
	qs := [][2]int64{{0, longestBO}, {10, longestBO - 1}, {0, 1 << 48}, {5, 8}, {0, longestBO}}
	// The first query exceeds signed 64-bit range on ordinary caption holds.
	a.check(t, qs)
	// With 65536 per step the third query reaches 2^64 exactly on addition.
	for _, hold := range []int64{65536, 1_000_000, -1_000_000, 0} {
		for i := range a.cost {
			a.cost[i] = hold
		}
		a.check(t, qs)
	}
}

func TestBOCancellingReel(t *testing.T) {
	var a galleryBO
	a.run(2, 0, 1_000_000, -1_000_000)
	a.run(2, 1, -125, 125)
	a.run(1, 3, 700, 0)
	// A complete lap costs zero. The entry and partial lap still matter.
	a.check(t, [][2]int64{
		{4, longestBO}, {3, longestBO - 1}, {0, longestBO}, {2, 3},
		{1, longestBO - 1}, {4, 2}, {0, longestBO - 1}, {4, longestBO},
	})
}
