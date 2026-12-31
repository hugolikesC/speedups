package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Fixtures use whole kilometres, cents per kilometre and dispatch fees.
type network struct {
	next []int
	cost []int64
}

func (g *network) add(km []int64, haul, freight, fee int64, joins []int) {
	base := len(g.next)
	size := 2 * len(km)
	for i := 0; i < size; i++ {
		s := i
		rate := freight - haul
		if i >= len(km) {
			s = size - 1 - i
			rate = -haul
		}
		g.next = append(g.next, base+(i+1)%size)
		g.cost = append(g.cost, rate*km[s]-fee)
	}
	for i, target := range joins {
		g.next = append(g.next, base+target)
		g.cost = append(g.cost, -haul*int64(11+i)-fee)
	}
}

func solveChecked(t *testing.T, g network, q [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	states, fees, requests := slices.Clone(g.next), slices.Clone(g.cost), slices.Clone(q)
	ends, sums := Solve(g.next, g.cost, q)
	if !slices.Equal(g.next, states) || !slices.Equal(g.cost, fees) || !slices.Equal(q, requests) {
		t.Fatal("input changed")
	}
	if len(ends) != len(q) || len(sums) != len(q) {
		t.Fatalf("answer lengths %d and %d for %d queries", len(ends), len(sums), len(q))
	}
	for i, v := range sums {
		if v == nil {
			t.Fatalf("missing sum at %d", i)
		}
	}
	return ends, sums
}

func compareDirect(t *testing.T, g network, q [][2]int64) {
	t.Helper()
	ends, sums := solveChecked(t, g, q)
	for i, request := range q {
		x := int(request[0])
		var total int64
		for k := int64(0); k < request[1]; k++ {
			total += g.cost[x]
			x = g.next[x]
		}
		if ends[i] != x || sums[i].Cmp(big.NewInt(total)) != 0 {
			t.Fatalf("query %v got %d %v want %d %d", request, ends[i], sums[i], x, total)
		}
	}
}

func allStarts(t *testing.T, g network) {
	t.Helper()
	var requests [][2]int64
	for i := len(g.next) - 1; i >= 0; i-- {
		for _, h := range []int64{77, 0, 1, 2, 3, 4, 5, 10, 12, 13, 14, 15, 23, 24, 25, 37, 38, 39, 77, 99} {
			requests = append(requests, [2]int64{int64(i), h})
		}
	}
	compareDirect(t, g, requests)
	// Force local route discovery, including chunks spanning two corridors.
	for len(requests) > 0 {
		n := min(13, len(requests))
		compareDirect(t, g, requests[:n])
		requests = requests[n:]
	}
}

func TestRouteShapes(t *testing.T) {
	shunt := network{[]int{0}, []int64{-617}}
	compareDirect(t, shunt, nil)
	allStarts(t, shunt)
	// A final two-leg route with no margin over a complete lap.
	allStarts(t, network{[]int{1, 0}, []int64{8000, -8000}})
	allStarts(t, network{[]int{1, 0, 1}, []int64{8000, -8000, -2000}})
	var many network
	for length := 2; length <= 12; length++ {
		km := make([]int64, length)
		for k := range km {
			km[k] = int64(30 + 11*k + length)
		}
		// Sidings enter the first return leg, the yard and another siding.
		many.add(km, 75, 174, 420, []int{length, 0, 2 * length})
	}
	allStarts(t, many)

	// Fourteen shop departures before entering a 24-leg route. Every
	// shop links to the preceding state, including the first shop.
	var deep network
	joins := make([]int, 14)
	for i := range joins {
		joins[i] = 23 + i
	}
	deep.add([]int64{180, 31, 72, 49, 81, 166, 135, 120, 152, 67, 113, 104}, 105, 135, 800, joins)
	allStarts(t, deep)
}

func TestLongMargins(t *testing.T) {
	// Two equal outbound legs each earn 35,800 cents on the first route.
	// Each return costs 8,300. On the second route they earn 4,600 and
	// cost 19,700 respectively. The feeder charges are separate.
	g := network{
		[]int{1, 2, 3, 0, 3, 4, 7, 8, 9, 6, 9},
		[]int64{35800, 35800, -8300, -8300, -1100, -2000, 4600, 4600, -19700, -19700, -1850},
	}
	const h int64 = 1_000_000_000_000_000
	type example struct {
		start, ticks     int64
		end              int
		mean, adjustment int64
	}
	tests := []example{
		{0, h, 0, 13750, 0},
		{1, h - 1, 0, 13750, -35800},
		{2, h - 2, 0, 13750, -71600},
		{3, h - 3, 0, 13750, -63300},
		{4, h, 2, 13750, 7200},
		{5, h, 1, 13750, -30600},
		{6, h, 6, -7550, 0},
		{8, h - 1, 7, -7550, -4600},
		{10, h, 8, -7550, 17850},
	}
	for _, repetitions := range []int{1, 3} {
		var requests [][2]int64
		for range repetitions {
			for _, c := range tests {
				requests = append(requests, [2]int64{c.start, c.ticks})
			}
		}
		ends, sums := solveChecked(t, g, requests)
		for i, q := range requests {
			c := tests[i%len(tests)]
			want := new(big.Int).Mul(big.NewInt(h), big.NewInt(c.mean))
			want.Add(want, big.NewInt(c.adjustment))
			if ends[i] != c.end || sums[i].Cmp(want) != 0 {
				t.Fatalf("query %v got %d %v want %d %v", q, ends[i], sums[i], c.end, want)
			}
		}
		if repetitions > 1 {
			copySum := new(big.Int).Set(sums[0])
			sums[0].SetInt64(1)
			if sums[len(tests)].Cmp(copySum) != 0 {
				t.Fatal("repeated answers share storage")
			}
		}
	}
	const safeLaps int64 = (1<<63 - 1) / 55000
	for _, laps := range []int64{safeLaps - 2000, safeLaps, safeLaps + 1} {
		ends, sums := solveChecked(t, g, [][2]int64{{0, 4 * laps}})
		want := new(big.Int).Mul(big.NewInt(55000), big.NewInt(laps))
		if ends[0] != 0 || sums[0].Cmp(want) != 0 {
			t.Fatalf("error near the signed limit with %d laps", laps)
		}
	}
	_, sums := solveChecked(t, network{[]int{0}, []int64{-800}}, [][2]int64{{0, h}, {0, h}})
	sums[0].SetInt64(7)
	if sums[1].Cmp(big.NewInt(-800*h)) != 0 {
		t.Fatal("incorrect or aliased shunt margin")
	}
}
