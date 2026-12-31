package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Use the original pair order and exact arithmetic for every multiplication.
func destinationPairs(left, right []Row) *big.Int {
	total := new(big.Int)
	for _, flow := range left {
		for _, page := range right {
			if page[0] == flow[1] {
				product := new(big.Int).Mul(big.NewInt(page[3]), big.NewInt(flow[3]))
				total.Add(total, product)
			}
		}
	}
	return total
}

func checkDestinations(t *testing.T, left, right []Row) {
	t.Helper()
	beforeLeft := append([]Row(nil), left...)
	beforeRight := append([]Row(nil), right...)
	want := destinationPairs(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("left %v right %v gave %v, expected %s", left, right, got, want)
	}
	for i := range left {
		if beforeLeft[i] != left[i] {
			t.Fatal("traffic table changed")
		}
	}
	for i := range right {
		if beforeRight[i] != right[i] {
			t.Fatal("page table changed")
		}
	}
}

func TestDestinationInputs(t *testing.T) {
	rng := rand.New(rand.NewSource(26481))
	choices := []int64{-1000000, -37, -1, 0, 1, 19, 1000000}
	makeRows := func(n int) []Row {
		rows := make([]Row, n)
		for i := range rows {
			for j := range rows[i] {
				rows[i][j] = choices[rng.Intn(len(choices))]
			}
		}
		return rows
	}
	for trial := 0; trial < 360; trial++ {
		left := makeRows(rng.Intn(11))
		right := makeRows(rng.Intn(12))
		switch trial % 6 {
		case 0:
			v := choices[rng.Intn(len(choices))]
			for i := range left {
				left[i][1] = v
			}
			for i := range right {
				right[i][0] = v
			}
		case 1:
			for i := range left {
				left[i][1] = int64(i)*100003 - 500000
			}
			for i := range right {
				right[i][0] = int64(len(right)-1-i)*100003 - 500000
			}
		case 2:
			right = append([]Row(nil), left...)
		case 3:
			for i := range left {
				left[i][1] = int64(rng.Intn(5)) - 3
			}
			for i := range right {
				right[i][0] = int64(rng.Intn(7)) - 4
			}
		case 4:
			if len(left) > 1 {
				left[1] = left[0]
			}
			if len(right) > 1 {
				right[1] = right[0]
			}
		}
		checkDestinations(t, left, right)
	}
}

func TestOrientationAndOwnership(t *testing.T) {
	traffic := []Row{{7, -1, 0, 4}, {7, -1, 0, -3}, {-1, 7, 0, -5}, {3, 7, 8, 0}}
	pages := []Row{{-1, 3, 4, 6}, {7, -1, 0, -8}, {-1, 3, 4, 6}}
	checkDestinations(t, traffic, pages)
	checkDestinations(t, pages, traffic)
	checkDestinations(t, traffic, traffic)
	checkDestinations(t, nil, pages)
	checkDestinations(t, traffic, nil)
	checkDestinations(t, []Row{{1, -1000000, 0, 1000000}}, []Row{{-1000000, 1, 0, -1000000}})
	a, b := Solve(nil, nil), Solve(nil, nil)
	if a == nil || b == nil || a == b || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("expected fresh zeros")
	}
	a.SetInt64(-2)
	if b.Sign() != 0 {
		t.Fatal("shared result storage")
	}
}

func TestLargeGroups(t *testing.T) {
	const n = 4096
	left, right := make([]Row, n), make([]Row, n)
	for i := range left {
		left[i] = Row{0, -1, 0, 1000000}
		right[i] = Row{-1, 0, 0, -1000000}
	}
	// Exercise a single key, two adjacent keys and two widely separated keys.
	for _, last := range []int64{-1, 0, 1000000} {
		left[n-1][1], right[n-1][0] = last, last
		pairs := int64((n-1)*(n-1) + 1)
		if last == -1 {
			pairs = n * n
		}
		want := new(big.Int).Mul(big.NewInt(pairs), big.NewInt(-1000000000000))
		got := Solve(left, right)
		if got == nil || got.Cmp(want) != 0 || want.IsInt64() {
			t.Fatalf("last ID %d gave %v, expected %s", last, got, want)
		}
	}
}

func TestCancellationAcrossBlocks(t *testing.T) {
	const n = 6144
	left, right := make([]Row, n), make([]Row, n)
	for i := range left {
		left[i] = Row{0, 12, 0, 1000000}
		right[i] = Row{12, 0, 0, 1000000}
		if i >= n/2 {
			right[i][3] = -1000000
		}
	}
	left[n-1][1] = 11
	// The first half of the scan exceeds int64. Opposite weights then
	// cancel except for one extra line at each matching traffic row.
	right[n-1][3]++
	want := big.NewInt((n - 1) * 1000000)
	if got := Solve(left, right); got == nil || got.Cmp(want) != 0 {
		t.Fatalf("cancellation gave %v, expected %s", got, want)
	}
}
