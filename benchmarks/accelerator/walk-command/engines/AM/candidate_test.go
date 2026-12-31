package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func runQueries(t *testing.T, next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	savedNext, savedCost, savedQueries := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	ends, sums := Solve(next, cost, queries)
	if !slices.Equal(next, savedNext) || !slices.Equal(cost, savedCost) || !slices.Equal(queries, savedQueries) {
		t.Fatal("input changed")
	}
	if len(ends) != len(queries) || len(sums) != len(queries) {
		t.Fatalf("wanted %d endpoints and sums, got %d and %d", len(queries), len(ends), len(sums))
	}
	for i, z := range sums {
		if z == nil {
			t.Fatalf("nil total for query %d", i)
		}
	}
	return ends, sums
}

func literalBatch(t *testing.T, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	ends, sums := runQueries(t, next, cost, queries)
	for i, q := range queries {
		x := int(q[0])
		var total int64
		for left := q[1]; left > 0; left-- {
			total += cost[x]
			x = next[x]
		}
		if ends[i] != x || sums[i].Cmp(big.NewInt(total)) != 0 {
			t.Fatalf("query %d %v got %d %v want %d %d, next %v cost %v", i, q, ends[i], sums[i], x, total, next, cost)
		}
	}
}

func TestSeededWorkflows(t *testing.T) {
	rng := rand.New(rand.NewSource(517783))
	literalBatch(t, []int{0}, []int64{0}, nil)
	for trial := 0; trial < 512; trial++ {
		n := 1 + rng.Intn(64)
		next := make([]int, n)
		cost := make([]int64, n)
		for i := range next {
			next[i] = rng.Intn(n)
			cost[i] = int64(rng.Intn(2000001) - 1000000)
		}
		count := 12 + rng.Intn(17)
		if trial%4 == 0 {
			count = 1
		}
		common := int64(rng.Intn(n))
		queries := make([][2]int64, count)
		for i := range queries {
			start := int64(rng.Intn(n))
			if trial%4 == 1 {
				start = common
			}
			queries[i] = [2]int64{start, int64(rng.Intn(201))}
		}
		if count > 1 {
			queries[1] = queries[0]
			queries[2][1] = 0
			queries[3][1] = 1
			queries[4][1] = 8
			queries[5][1] = 9
		}
		literalBatch(t, next, cost, queries)
	}
}

func TestTraceBoundaries(t *testing.T) {
	for _, n := range []int{1, 2, 7, 8, 9, 23, 24, 25, 26, 79, 151} {
		next := make([]int, n)
		cost := make([]int64, n)
		for i := range next {
			next[i] = i + 1
			cost[i] = int64(11*i - 413)
		}
		for _, entry := range []int{0, n / 3, n - 1} {
			next[n-1] = entry
			var queries [][2]int64
			for _, steps := range []int{0, 1, 2, 8, 9, 23, 24, 25, n - 1, n, n + 1, 2*n + entry, 4*n + 3} {
				q := [2]int64{0, int64(steps)}
				queries = append(queries, q)
				literalBatch(t, next, cost, [][2]int64{q})
			}
			literalBatch(t, next, cost, queries)
		}
	}
}

func scaled(times, rate, extra int64) *big.Int {
	z := new(big.Int).Mul(big.NewInt(times), big.NewInt(rate))
	return z.Add(z, big.NewInt(extra))
}

type prediction struct {
	start, ticks int64
	end          int
	sum          *big.Int
}

func comparePredictions(t *testing.T, next []int, cost []int64, samples []prediction) {
	t.Helper()
	queries := make([][2]int64, len(samples))
	for i, sample := range samples {
		queries[i] = [2]int64{sample.start, sample.ticks}
	}
	ends, sums := runQueries(t, next, cost, queries)
	for i, want := range samples {
		oneEnd, oneSum := runQueries(t, next, cost, queries[i:i+1])
		if ends[i] != want.end || sums[i].Cmp(want.sum) != 0 || oneEnd[0] != want.end || oneSum[0].Cmp(want.sum) != 0 {
			t.Fatalf("query %v got batch %d %v and solo %d %v, want %d %v", queries[i], ends[i], sums[i], oneEnd[0], oneSum[0], want.end, want.sum)
		}
	}
}

func TestHugeTotals(t *testing.T) {
	const h int64 = 1_000_000_000_000_000
	next := []int{0, 1, 3, 2, 5, 4, 7, 8, 6, 2, 4, 0, 1}
	cost := []int64{1000000, -1000000, 1000000, 999999, -1000000, -999999, 800000, -900000, 100000, -42, 33, -909, 1}
	comparePredictions(t, next, cost, []prediction{
		{0, h, 0, scaled(h, 1000000, 0)},
		{1, h, 1, scaled(h, -1000000, 0)},
		{2, h, 2, scaled(h/2, 1999999, 0)},
		{3, h - 1, 2, scaled(h/2-1, 1999999, 999999)},
		{4, h, 4, scaled(h/2, -1999999, 0)},
		{6, h, 7, big.NewInt(800000)},
		{7, h - 1, 7, big.NewInt(0)},
		{8, h - 2, 7, big.NewInt(900000)},
		{9, h, 3, scaled(h/2-1, 1999999, 1000000-42)},
		{10, h, 5, scaled(h/2-1, -1999999, -1000000+33)},
		{11, h, 0, scaled(h-1, 1000000, -909)},
		{12, h, 1, scaled(h-1, -1000000, 1)},
	})
}

func TestCarriesAndSigns(t *testing.T) {
	// A complete pair contributes either 65536 or -65536. Partial
	// pairs can move a total to either side of an exact power of two.
	next := []int{1, 0, 3, 2, 5, 4, 7, 6}
	cost := []int64{-1, 65537, 1, -65537, -7, 8, 7, -8}
	var samples []prediction
	for _, bits := range []uint{63, 64} {
		laps := int64(1) << (bits - 16)
		edge := new(big.Int).Lsh(big.NewInt(1), bits)
		below := new(big.Int).Sub(edge, big.NewInt(1))
		above := new(big.Int).Add(edge, big.NewInt(1))
		samples = append(samples,
			prediction{0, 2*laps + 1, 1, below},
			prediction{1, 2*laps - 1, 0, above},
			prediction{2, 2*laps + 1, 3, new(big.Int).Neg(below)},
			prediction{3, 2*laps - 1, 2, new(big.Int).Neg(above)},
			prediction{2, 2 * laps, 2, new(big.Int).Neg(edge)},
		)
	}
	samples = append(samples,
		prediction{4, 9, 5, big.NewInt(-3)},
		prediction{6, 9, 7, big.NewInt(3)},
		prediction{6, 15, 7, big.NewInt(0)},
	)
	comparePredictions(t, next, cost, samples)
}

func TestMergingPaths(t *testing.T) {
	// Ten thousand leaves feed one shared chain terminating in a self-loop.
	const n, split = 20000, 10000
	next := make([]int, n)
	cost := make([]int64, n)
	queries := make([][2]int64, n)
	for i := range next {
		switch {
		case i == 0:
			next[i], cost[i] = 0, -1000000
		case i < split:
			next[i], cost[i] = i-1, int64(2*i-9977)
		default:
			next[i], cost[i] = split-1, int64(i-17000)
		}
		depth := int64(min(i, split))
		var ticks int64
		switch i % 5 {
		case 0:
			ticks = depth / 2
		case 1:
			ticks = depth
		case 2:
			ticks = depth + 1
		case 3:
			ticks = 1_000_000_000_000_000 - int64(i)
		case 4:
			ticks = depth - 1
		}
		queries[i] = [2]int64{int64(i), ticks}
	}
	ends, sums := runQueries(t, next, cost, queries)
	for i, q := range queries {
		x, left := q[0], q[1]
		var sum int64
		if x >= split && left != 0 {
			sum = x - 17000
			x = split - 1
			left--
		}
		steps := min(x, left)
		y := x - steps
		// The chain departs from x down through y+1 inclusive.
		sum += steps * (x + y + 1 - 9977)
		want := scaled(left-steps, -1000000, sum)
		if ends[i] != int(y) || sums[i].Cmp(want) != 0 {
			t.Fatalf("merge query %v got %d %v want %d %v", q, ends[i], sums[i], y, want)
		}
	}
}

func TestIndependentResults(t *testing.T) {
	next := []int{1, 0}
	cost := []int64{1000000, 1000000}
	const h int64 = 1_000_000_000_000_000
	queries := [][2]int64{{0, h}, {0, h}, {1, h}, {0, 0}, {0, 0}}
	_, sums := runQueries(t, next, cost, queries)
	sums[0].SetInt64(17)
	sums[3].SetInt64(43)
	want := scaled(h, 1000000, 0)
	if sums[1].Cmp(want) != 0 || sums[2].Cmp(want) != 0 || sums[4].Sign() != 0 {
		t.Fatal("mutating one answer changed another")
	}
	cost[0] = -1000000
	_, updated := runQueries(t, next, cost, queries)
	if updated[0].Sign() != 0 || sums[1].Cmp(want) != 0 {
		t.Fatal("answers leaked between calls")
	}
}

func TestLocalCollisions(t *testing.T) {
	// These distinct positions all start in local slot zero.
	const stride = 129
	for _, length := range []int{63, 64, 65, 90} {
		next := make([]int, stride*length)
		cost := make([]int64, len(next))
		for i := 0; i < length; i++ {
			next[stride*i] = stride * (i + 1)
			cost[stride*i] = int64(100 - i*7)
		}
		next[stride*(length-1)] = stride * 17
		literalBatch(t, next, cost, [][2]int64{{0, 63}, {0, 64}, {0, 65}, {0, 90}, {0, 240}})
		literalBatch(t, next, cost, [][2]int64{{0, 64}, {stride, 64}, {2 * stride, 62}, {0, 1}})
		literalBatch(t, next, cost, [][2]int64{{0, 65}, {stride, 65}, {2 * stride, 230}, {stride, 65}})
	}
}

func TestAllCyclePhases(t *testing.T) {
	const n = 257
	next := make([]int, n)
	cost := make([]int64, n)
	queries := make([][2]int64, n)
	for i := range next {
		next[i] = (i + 1) % n
		cost[i] = int64(100000 + 2*i + 1 - n)
		queries[i] = [2]int64{int64(i), 1_000_000_000_000_000 - int64(13*i)}
	}
	ends, sums := runQueries(t, next, cost, queries)
	for i, q := range queries {
		// The nonconstant part has prefix k*(k-n), zero at each wrap.
		start := q[0]
		end := (start + q[1]) % n
		want := scaled(q[1], 100000, end*(end-n)-start*(start-n))
		if ends[i] != int(end) || sums[i].Cmp(want) != 0 {
			t.Fatalf("phase %d got %d %v want %d %v", i, ends[i], sums[i], end, want)
		}
	}
}
