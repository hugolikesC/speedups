package expert

import (
	"math/big"
	"testing"
)

// Evaluate the original ordered pairs without indexes or expanded products.
func pairSum(left, right []Row) *big.Int {
	sum := new(big.Int)
	var dh, dl, value big.Int
	for _, x := range left {
		for _, y := range right {
			if x[1] == y[1] {
				continue
			}
			dh.Sub(dh.SetInt64(x[2]), value.SetInt64(y[2]))
			dl.Sub(dl.SetInt64(x[3]), value.SetInt64(y[3]))
			sum.Add(sum, value.Mul(&dh, &dl))
		}
	}
	return sum
}

func checkPairSum(t *testing.T, trial int, left, right []Row) {
	t.Helper()
	a := append([]Row(nil), left...)
	b := append([]Row(nil), right...)
	want := pairSum(a, b)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("case %d got %v, want %v for %v and %v", trial, got, want, a, b)
	}
	for i := range a {
		if a[i] != left[i] {
			t.Fatalf("case %d changed left row %d", trial, i)
		}
	}
	for i := range b {
		if b[i] != right[i] {
			t.Fatalf("case %d changed right row %d", trial, i)
		}
	}
}

func TestOrderedPairs(t *testing.T) {
	seed := int64(189723)
	next := func(n int) int {
		seed = (seed * 48271) % 2147483647
		return int(seed % int64(n))
	}
	samples := [...]int64{-1000000, -999999, -81, -5, -1, 0, 1, 2, 17, 999999, 1000000}
	makeRows := func(n int) []Row {
		rows := make([]Row, n)
		for i := range rows {
			for j := range rows[i] {
				rows[i][j] = samples[next(len(samples))]
			}
		}
		return rows
	}
	for trial := 0; trial < 480; trial++ {
		left := makeRows(2 + next(12))
		right := makeRows(2 + next(12))
		switch trial % 12 {
		case 0:
			left = nil
		case 1:
			left = left[:1]
		case 2:
			for i := range left {
				left[i][1] = -2
			}
			for i := range right {
				right[i][1] = -2
			}
		case 3:
			// Every key distinct, with a large gap between adjacent keys.
			for i := range left {
				left[i][1] = -1 - int64(i)*50000
			}
			for i := range right {
				right[i][1] = 1 + int64(i)*50000
			}
		case 4:
			// Dense left domain with missing keys on either side and inside.
			for i := range left {
				left[i][1] = int64(2*(i%2)) - 2
			}
			for i := range right {
				right[i][1] = int64(next(5)) - 3
			}
		case 5:
			right = append([]Row(nil), left...)
			for i := range right {
				right[i][0] = 0
			}
		case 6:
			right = left
		case 7:
			// Equal lengths with one mismatch at the last position.
			right = append([]Row(nil), left...)
			k := 1 + next(3)
			x := &right[len(right)-1][k]
			if *x == 1000000 {
				*x = 999999
			} else {
				*x = *x + 1
			}
		case 8:
			left[len(left)-1] = left[0]
			right[1] = right[0]
		case 9:
			// Shared backing storage with different offset and length.
			right = left[1:]
		case 10:
			for i := range left {
				left[i][1] = int64(i%3) - 8
			}
			right = append([]Row(nil), left...)
			for i, j := 0, len(right)-1; i < j; i, j = i+1, j-1 {
				right[i], right[j] = right[j], right[i]
			}
		}
		checkPairSum(t, trial, left, right)
		checkPairSum(t, trial, right, left)
	}
}

func TestIndependentZeroResults(t *testing.T) {
	a, b := Solve(nil, nil), Solve(nil, nil)
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("missing zero result")
	}
	a.SetInt64(9)
	if b.Sign() != 0 {
		t.Fatal("zero answers shared storage")
	}
}

func TestAnalyticExtremes(t *testing.T) {
	const n = 16384
	const u = 1000000
	left, right := make([]Row, n), make([]Row, n)
	check := func(name string, want *big.Int) {
		t.Helper()
		got := Solve(left, right)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("%s got %v, want %v", name, got, want)
		}
	}

	// Every pair differs by two million in both coordinates.
	for i := range left {
		left[i] = Row{0, -u, u, u}
		right[i] = Row{0, u, -u, -u}
	}
	full := new(big.Int).Mul(big.NewInt(n*n), big.NewInt(4*u*u))
	check("maximum positive", full)
	for i := range left {
		left[i][3] = -u
		right[i][3] = u
	}
	check("maximum negative", new(big.Int).Neg(full))

	// Positive and negative half sums exceed int64. Only a one-line edit survives.
	for i := range left {
		left[i][3] = 0
		if i < n/2 {
			right[i][3] = -u
		}
	}
	check("cancellation", new(big.Int))
	right[n-1][3]--
	check("residual", big.NewInt(2*u*n))

	// Equal bindings in separate arrays. Exactly half the ordered pairs cross folders.
	for i := range left {
		left[i] = Row{0, -1, u, -u}
		if i >= n/2 {
			left[i] = Row{0, 0, -u, u}
		}
		right[i] = left[i]
		right[i][0] = int64(i)
	}
	want := new(big.Int).Rsh(full, 1)
	check("negative self join", want.Neg(want))
}
