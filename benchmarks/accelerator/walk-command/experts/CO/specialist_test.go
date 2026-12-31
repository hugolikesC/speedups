package expert

import (
	"math/big"
	"slices"
	"testing"
)

type feeder struct{ length, target int }

type tracks struct {
	next []int
	cost []int64
}

// Targets in these fixtures are relative to the start of their sorter.
func (a *tracks) sorter(period int, bias int64, lines ...feeder) {
	base := len(a.next)
	for i := 0; i < period; i++ {
		w := bias + int64((17*i+3)%121) - 60
		if i == period-1 {
			w += 150
		}
		a.next = append(a.next, base+(i+1)%period)
		a.cost = append(a.cost, w)
	}
	for _, line := range lines {
		for j := 1; j < line.length; j++ {
			a.next = append(a.next, len(a.next)+1)
			a.cost = append(a.cost, -20-int64(j))
		}
		a.next = append(a.next, base+line.target)
		a.cost = append(a.cost, 100+int64(line.target%211))
	}
}

func (a *tracks) longestSorter() {
	// A final sorter can absorb 23 leftover sensors. The 56 feeder
	// lines below form a single chain, with a shortened final line.
	lines := []feeder{{4, 83}}
	for start := 124; start < 343; start += 4 {
		lines = append(lines, feeder{min(4, 343-start), start - 4})
	}
	a.sorter(120, -31, lines...)
}

func runChecked(t *testing.T, a tracks, q [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	n0, c0, q0 := slices.Clone(a.next), slices.Clone(a.cost), slices.Clone(q)
	states, totals := Solve(a.next, a.cost, q)
	if !slices.Equal(n0, a.next) || !slices.Equal(c0, a.cost) || !slices.Equal(q0, q) {
		t.Fatal("an input changed")
	}
	if len(states) != len(q) || len(totals) != len(q) {
		t.Fatalf("received %d states and %d totals for %d requests", len(states), len(totals), len(q))
	}
	seen := make(map[*big.Int]bool, len(q))
	for i, v := range totals {
		if v == nil || seen[v] {
			t.Fatalf("missing or shared pointer for query %d", i)
		}
		seen[v] = true
	}
	return states, totals
}

// The oracle follows individual departures and recognizes a repeated sensor
// without assuming any numbered runs or inferring entry coordinates.
func referenceWalk(a tracks, start int, ticks int64) (int, *big.Int) {
	seen := make(map[int]int)
	var order []int
	prefix := []int64{0}
	x := start
	for int64(len(order)) < ticks {
		if j, ok := seen[x]; ok {
			size := int64(len(order) - j)
			remaining := ticks - int64(j)
			dest := j + int(remaining%size)
			lap := prefix[len(order)] - prefix[j]
			total := new(big.Int).Mul(big.NewInt(remaining/size), big.NewInt(lap))
			total.Add(total, big.NewInt(prefix[dest]))
			return order[dest], total
		}
		seen[x] = len(order)
		order = append(order, x)
		prefix = append(prefix, prefix[len(prefix)-1]+a.cost[x])
		x = a.next[x]
	}
	return x, big.NewInt(prefix[len(order)])
}

func checkAgainstWalk(t *testing.T, a tracks, q [][2]int64) {
	t.Helper()
	states, totals := runChecked(t, a, q)
	for i, request := range q {
		v, z := referenceWalk(a, int(request[0]), request[1])
		if states[i] != v || totals[i].Cmp(z) != 0 {
			t.Fatalf("query %d %v got (%d,%v) want (%d,%v)", i, request, states[i], totals[i], v, z)
		}
	}
}

func TestSorterLayouts(t *testing.T) {
	var singleton, pair, short, mixed tracks
	singleton.sorter(1, 15)
	pair.sorter(1, -5, feeder{1, 0})
	short.sorter(15, 7, feeder{9, 13})
	mixed.sorter(36, 32, feeder{4, 17}, feeder{16, 38}, feeder{7, 51}, feeder{8, 58}, feeder{1, 66})
	mixed.sorter(62, 0, feeder{24, 11}, feeder{10, 68})
	mixed.longestSorter()
	zeroLap := tracks{[]int{1, 2, 3, 0, 5, 6, 7, 2}, []int64{-50, -50, -50, 150, -50, -55, -22, 212}}
	for _, a := range []tracks{singleton, pair, short, mixed, zeroLap} {
		checkAgainstWalk(t, a, nil)
		for _, h := range []int64{0, 1, 2, 5, 17, 26, 83, 128, 223, 344, 1000000000000000} {
			var q [][2]int64
			for i := len(a.next) - 1; i >= 0; i-- {
				k := h - int64(len(q))%(h-h/2+1)
				q = append(q, [2]int64{int64(i), k})
			}
			q = append(q, q[0], q[len(q)/2])
			checkAgainstWalk(t, a, q)
		}
	}
}

func TestAllJunctions(t *testing.T) {
	var a tracks
	a.longestSorter()
	var q [][2]int64
	for k := int64(0); k <= 345; k++ {
		q = append(q, [2]int64{340, k}, [2]int64{342, 345 - k})
	}
	checkAgainstWalk(t, a, q)
}

func TestSparseLargeLayout(t *testing.T) {
	var a tracks
	lines := []feeder{{20, 128}, {20, 0}, {20, 179}, {20, 175}, {20, 221}, {20, 12}, {20, 219}, {20, 281}}
	for i := 0; i < 625; i++ {
		a.sorter(160, int64(i%71)-35, lines...)
	}
	checkAgainstWalk(t, a, [][2]int64{{199999, 1000000000000000}, {199680, 999999999999993},
		{319, 999999999999996}, {65535, 999999999999937}, {199999, 1000000000000000}})
}

func TestWideSumsAndIsolation(t *testing.T) {
	// The same layout with the wider permitted cost range exercises the
	// big-integer fallback even though generated delays have smaller magnitudes.
	for _, sign := range []int64{-1, 1} {
		a := tracks{next: []int{1, 2, 0, 4, 5, 2}, cost: make([]int64, 6)}
		for i := range a.cost {
			a.cost[i] = sign * 1000000
		}
		var q [][2]int64
		for _, k := range []int64{1000000000000000, 9000000000000, 9000000000001,
			9223372036854, 9223372036855, 0, 1, 2, 3} {
			for v := range a.next {
				q = append(q, [2]int64{int64(v), k})
			}
		}
		q = append(q, q[0])
		states, totals := runChecked(t, a, q)
		for i, request := range q {
			origin, k := request[0], request[1]
			want := new(big.Int).Mul(big.NewInt(k), big.NewInt(sign*1000000))
			dest := origin + k
			switch {
			case origin < 3:
				dest %= 3
			case dest >= 6:
				dest = (2 + dest - 6) % 3
			}
			if totals[i].Cmp(want) != 0 || states[i] != int(dest) {
				t.Fatalf("wide layout mismatch for %v", request)
			}
		}
		if totals[0].IsInt64() || totals[0].Sign() != int(sign) {
			t.Fatal("missing signed overflow coverage")
		}
		saved := new(big.Int).Set(totals[0])
		totals[0].Add(totals[0], big.NewInt(7))
		totals[0].SetBit(totals[0], 160, 1)
		_, again := runChecked(t, a, q)
		if totals[len(q)-1].Cmp(saved) != 0 || again[0].Cmp(saved) != 0 {
			t.Fatal("another answer changed with the first")
		}
	}
}

func TestSmallAnswerStorage(t *testing.T) {
	a := tracks{[]int{1, 2, 3, 0, 5, 6, 7, 2}, []int64{-50, -50, -50, 150, -50, -55, -22, 212}}
	q := [][2]int64{{7, 1}, {7, 1}, {4, 0}, {4, 6}, {4, 6}}
	_, sums := runChecked(t, a, q)
	for i, query := range q {
		_, want := referenceWalk(a, int(query[0]), query[1])
		if sums[i].Cmp(want) != 0 {
			t.Fatalf("small answer %d", i)
		}
	}
	saved := new(big.Int).Set(sums[4])
	sums[0].SetInt64(-1)
	sums[2].SetInt64(19)
	sums[3].Lsh(sums[3], 160)
	a.cost[7]++
	_, again := runChecked(t, a, q)
	if sums[1].Cmp(big.NewInt(212)) != 0 || sums[4].Cmp(saved) != 0 ||
		again[4].Cmp(new(big.Int).Add(saved, big.NewInt(1))) != 0 {
		t.Fatal("stored answer changed or stale delay reused")
	}
}
