package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

func pairOracle(left, right []Row) *big.Int {
	var a, b, difference big.Int
	result := new(big.Int)
	for i := range left {
		a.SetInt64(left[i][2])
		for j := range right {
			b.SetInt64(right[j][2])
			if a.Cmp(&b) > 0 {
				result.Add(result, difference.Sub(&a, &b))
			}
		}
	}
	return result
}

func checkPairSum(t *testing.T, left, right []Row) {
	t.Helper()
	savedLeft := append([]Row(nil), left...)
	savedRight := append([]Row(nil), right...)
	expected := pairOracle(left, right)
	result := Solve(left, right)
	if result == nil || result.Cmp(expected) != 0 {
		t.Fatalf("sum %v, expected %v for %v and %v", result, expected, left, right)
	}
	for i := range left {
		if left[i] != savedLeft[i] {
			t.Fatalf("left row %d changed", i)
		}
	}
	for i := range right {
		if right[i] != savedRight[i] {
			t.Fatalf("right row %d changed", i)
		}
	}
}

func TestHeadingPairs(t *testing.T) {
	rng := rand.New(rand.NewSource(24123))
	draw := func(n int) []Row {
		rows := make([]Row, n)
		for i := range rows {
			rows[i] = Row{int64(rng.Intn(5) - 2), int64(rng.Intn(11) - 5),
				int64(rng.Intn(2000001) - 1000000), int64(rng.Intn(31) - 15)}
		}
		return rows
	}
	for trial := 0; trial < 320; trial++ {
		left := draw(9 + rng.Intn(16))
		right := draw(9 + rng.Intn(16))
		switch trial % 10 {
		case 0:
			left = left[:rng.Intn(3)]
			right = right[:rng.Intn(5)]
		case 1:
			for i := range left {
				left[i][2] = -1000000
			}
			for i := range right {
				right[i][2] = -1000000
			}
		case 2:
			// Distinct sparse keys and opposite input orders.
			for i := range left {
				left[i][2] = 1000000 - 50000*int64(i)
			}
			for i := range right {
				right[i][2] = -999999 + 50000*int64(i)
			}
		case 3:
			right = left
		case 4:
			for i := range left {
				left[i][2] = int64(rng.Intn(9) - 5)
			}
			right = append([]Row(nil), left...)
			for i := range right {
				right[i][1] += 200
			}
		case 5:
			for i := range left {
				left[i][2] = int64(rng.Intn(7) - 5)
			}
			right = append([]Row(nil), left...)
			right[len(right)-1][2] = 1000000
		case 6:
			for i := range left {
				left[i][2] = int64(rng.Intn(20) - 10)
			}
			for i := range right {
				right[i][2] = int64(rng.Intn(6) - 3)
			}
		case 7:
			for i := range right {
				right[i][2] = 0
			}
			left[0][2], left[1][2] = -1000000, 1000000
		case 8:
			for i := range left {
				left[i] = Row{1, -1, int64(i%3) - 1, 7}
			}
			for i := range right {
				right[i] = Row{1, -1, int64(i%4) - 2, 7}
			}
		}
		checkPairSum(t, left, right)
		checkPairSum(t, right, left)
	}
}

func TestThresholdsAndEmptyResults(t *testing.T) {
	a, b := Solve(nil, nil), Solve([]Row{{1, 2, 3, 4}}, nil)
	if a == nil || b == nil || a == b || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("expected two fresh zeros")
	}
	left := []Row{{1, 1, 4, 0}, {1, 1, 4, 0}, {1, 1, -2, 0}}
	right := []Row{{7, -1, 4, 0}, {7, -1, -2, 0}, {7, -1, -2, 0}}
	if got := Solve(left, right); got == nil || got.Cmp(big.NewInt(24)) != 0 {
		t.Fatalf("unexpected tied result %v", got)
	}
	// The same two sets straddle the dense allocation and sort cutoffs.
	for _, width := range []int64{128, 129, 160, 161} {
		x, y := make([]Row, 81), make([]Row, 80)
		for i := range x {
			x[i][2] = int64(4*i) - 180
		}
		for i := range y {
			y[i][2] = -101 + int64(i)*(width-1)/79
		}
		checkPairSum(t, x, y)
		checkPairSum(t, y, x)
		checkPairSum(t, y, append([]Row(nil), y...))
	}
}

func TestMaximumGap(t *testing.T) {
	const n = 16384
	left, right := make([]Row, n), make([]Row, n)
	for i := range left {
		left[i][2], right[i][2] = 1000000, -1000000
	}
	want := new(big.Int).Lsh(big.NewInt(2000000), 28)
	if result := Solve(left, right); result == nil || result.Cmp(want) != 0 {
		t.Fatalf("maximum gap %v, expected %v", result, want)
	}
	if result := Solve(right, left); result == nil || result.Sign() != 0 {
		t.Fatalf("reverse order gave %v", result)
	}
	// For consecutive headings, a gap of d occurs exactly n-d times.
	// The same multiset in either order has total n(n-1)(n+1)/6.
	for i := range left {
		left[i][2] = int64(i - n/2)
		right[n-1-i][2] = left[i][2]
	}
	want.SetInt64(int64(n) * (n - 1) * (n + 1) / 6)
	for _, peers := range [][]Row{left, right} {
		if result := Solve(left, peers); result == nil || result.Cmp(want) != 0 {
			t.Fatalf("consecutive headings gave %v, expected %v", result, want)
		}
	}
}
