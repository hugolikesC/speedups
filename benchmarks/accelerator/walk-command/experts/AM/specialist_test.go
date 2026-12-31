package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Check short runs by charging each departure before moving.
func compareWalks(t *testing.T, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	links, fees, requests := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	states, sums := Solve(next, cost, queries)
	if !slices.Equal(next, links) || !slices.Equal(cost, fees) || !slices.Equal(queries, requests) {
		t.Fatal("input changed")
	}
	if len(states) != len(queries) || len(sums) != len(queries) {
		t.Fatal("wrong answer count")
	}
	for i, q := range queries {
		x := int(q[0])
		var net int64
		for step := int64(0); step < q[1]; step++ {
			net += cost[x]
			x = next[x]
		}
		if states[i] != x || sums[i] == nil || !sums[i].IsInt64() || sums[i].Int64() != net {
			t.Fatalf("request %v got (%d, %v), want (%d, %d)", q, states[i], sums[i], x, net)
		}
	}
	// Distinct values reveal shared pointers and overlapping backing words.
	for i, sum := range sums {
		sum.SetInt64(int64(i + 1))
	}
	for i, sum := range sums {
		if sum.Int64() != int64(i+1) {
			t.Fatalf("answer %d changed through another sum", i)
		}
	}
	if !slices.Equal(next, links) || !slices.Equal(cost, fees) || !slices.Equal(queries, requests) {
		t.Fatal("answer storage aliases inputs")
	}
}

func TestOneTray(t *testing.T) {
	compareWalks(t, []int{0}, []int64{-1}, nil)
	compareWalks(t, []int{0, 0}, []int64{-1, 4}, [][2]int64{{1, 0}, {1, 1}, {0, 1}, {0, 0}})
	compareWalks(t, []int{0}, []int64{-1}, [][2]int64{{0, 9}, {0, 0}, {0, 9}})
	// A final short press with a single recurring ticket and two rush jobs.
	compareWalks(t, []int{0, 2, 0}, []int64{-1, 3, 0}, [][2]int64{
		{1, 0}, {1, 1}, {1, 2}, {1, 3}, {2, 1}, {0, 0}, {1, 2}, {2, 4},
	})
}

// Each press rotates three trays in a different order from ticket numbers.
// Rush queues alternate among the three places where a tray starts.
func addPress(links []int, regular, queue int) {
	ring := make([]int, 0, regular)
	heads := [...]int{2, 0, 1}
	for _, head := range heads {
		for x := head; x < regular; x += 3 {
			ring = append(ring, x)
		}
	}
	for i, x := range ring {
		links[x] = ring[(i+1)%regular]
	}
	for x := regular; x < len(links); x++ {
		number := (x - regular) / queue
		if x+1 == len(links) || (x+1-regular)%queue == 0 {
			links[x] = heads[number%3]
		} else {
			links[x] = x + 1
		}
	}
}

func TestRotationsAndRushBoundaries(t *testing.T) {
	next := make([]int, 48+640+5)
	cost := make([]int64, len(next))
	press := 0
	for _, shape := range [][3]int{{48, 24, 1}, {640, 512, 24}, {5, 3, 2}} {
		links := next[press : press+shape[0]]
		addPress(links, shape[1], shape[2])
		for x := range links {
			links[x] += press
			cost[press+x] = int64(x%9) - 3
		}
		press += len(links)
	}
	var queries [][2]int64
	for x := len(next) - 1; x >= 0; x-- {
		for _, steps := range []int64{1, 0, 25, 23, 24, 512, 511, 513, 1539, 1} {
			queries = append(queries, [2]int64{int64(x), steps})
		}
	}
	compareWalks(t, next, cost, queries)
}

func TestLargeTicketNumbers(t *testing.T) {
	// Each rotation is one tray. One queue of 13 jobs ends each press.
	next := make([]int, 200000)
	cost := make([]int64, len(next))
	for i := range next {
		next[i] = i + 1
		if i%64 == 50 || i%64 == 63 {
			next[i] = i - i%64
		}
		cost[i] = int64(i%12) - 1
	}
	compareWalks(t, next, cost, [][2]int64{
		{199999, 16}, {65535, 2}, {65536, 97}, {199987, 13}, {199986, 51}, {0, 6},
	})
}

func TestHugeSignedTotals(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	// A two-ticket rotation, then a two-ticket queue resuming at ticket 1.
	next := []int{1, 0, 3, 1}
	queries := [][2]int64{
		{0, horizon}, {1, horizon - 1}, {2, horizon - 3}, {3, horizon},
		{2, horizon - 3}, {0, 0}, {1, horizon}, {0, horizon},
	}
	// Stress the full signed input bounds as well as ordinary paper savings.
	for _, rates := range [][2]int64{
		{1000000, 1000000}, {-1000000, -1000000}, {1000000, 999999},
		{-5000, -5000}, {575, -3}, {-3, -1}, {-8, 8},
	} {
		cost := []int64{rates[0], rates[1], 27, -3}
		states, sums := Solve(next, cost, queries)
		if len(states) != len(queries) || len(sums) != len(queries) {
			t.Fatal("missing answers")
		}
		for i, q := range queries {
			x, steps := q[0], q[1]
			var extra int64
			if x == 2 {
				x, steps, extra = 1, steps-2, 24
			} else if x == 3 {
				x, steps, extra = 1, steps-1, -3
			}
			want := big.NewInt(steps / 2)
			want.Mul(want, big.NewInt(rates[0]+rates[1]))
			if steps%2 == 1 {
				extra += rates[x]
				x = 1 - x
			}
			want.Add(want, big.NewInt(extra))
			if states[i] != int(x) || sums[i] == nil || sums[i].Cmp(want) != 0 {
				t.Fatalf("rates %v request %v got (%d, %v), want (%d, %v)", rates, q, states[i], sums[i], x, want)
			}
		}
		saved := new(big.Int).Set(sums[4])
		sums[2].Add(sums[2], big.NewInt(1))
		sums[2].Lsh(sums[2], 100)
		if sums[4].Cmp(saved) != 0 {
			t.Fatal("duplicate replies share storage")
		}
	}
}
