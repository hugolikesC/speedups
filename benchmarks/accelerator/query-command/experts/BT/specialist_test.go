package expert

import (
	"math/big"
	"testing"
)

func pairReference(left, right []Row) *big.Int {
	sum := new(big.Int)
	for _, a := range left {
		for _, b := range right {
			if a[1] == b[1] {
				diff := new(big.Int).Sub(big.NewInt(a[3]), big.NewInt(b[3]))
				sum.Add(sum, diff.Mul(diff, diff))
			}
		}
	}
	return sum
}

func checkWidths(t *testing.T, left, right []Row) {
	t.Helper()
	leftBefore := append([]Row(nil), left...)
	rightBefore := append([]Row(nil), right...)
	want := pairReference(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("got %v, want %v for %v and %v", got, want, left, right)
	}
	for i := range left {
		if leftBefore[i] != left[i] {
			t.Fatal("changed left input")
		}
	}
	for i := range right {
		if rightBefore[i] != right[i] {
			t.Fatal("changed right input")
		}
	}
}

func widthFixture(length, pattern, seed int) []Row {
	widths := [...]int64{-1000000, 1000000, -17, 0, 2, -1, 506, 4, -63381, 999999, 1}
	labels := [...]int64{-1000000, 1000000, 0, -53, 57}
	rows := make([]Row, length)
	for i := range rows {
		var key int64
		switch pattern {
		case 0:
			key = -1000000
		case 1:
			key = int64(i - length/2)
		case 2:
			key = labels[(3*i+seed)%len(labels)]
		case 3:
			key = int64((seed+7*i)%4 - 2)
		case 4:
			key = int64(900001 - i*77333)
		}
		width := widths[(seed+3*i)%len(widths)]
		rows[i] = Row{int64(i%3 - 2), key, int64(seed - 300), width}
		if pattern == 2 && i > 0 && i%4 == 0 {
			rows[i] = rows[i-1]
		}
	}
	return rows
}

func TestLayoutPairs(t *testing.T) {
	for trial := 0; trial < 320; trial++ {
		pattern := trial % 5
		left := widthFixture(trial%17, pattern, trial)
		right := widthFixture((trial*7+3)%19, pattern, trial+4)
		checkWidths(t, left, right)
		checkWidths(t, right, left)
		checkWidths(t, left, left)
		copyRows := append([]Row(nil), left...)
		for i := range copyRows {
			copyRows[i][0] = 1000000
			copyRows[i][2] = -1000000
		}
		checkWidths(t, left, copyRows)
		if len(copyRows) > 0 {
			// The final width can distinguish two otherwise identical inputs.
			copyRows[len(copyRows)-1][3] = -2
			checkWidths(t, left, copyRows)
		}
	}
}

func TestWidthBoundaries(t *testing.T) {
	a := []Row{{1, -3, 4, 1000000}, {1, -3, 4, 1000000}, {1, -1, 4, -1000000}}
	b := []Row{{1, -3, -9, -1000000}, {1, -2, 0, 8}, {1, -3, 1, 15}, {1, 1000000, 1, 9}}
	checkWidths(t, a, b)
	checkWidths(t, a[:1], b)
	checkWidths(t, a, b[3:])
	checkWidths(t, a, nil)
	checkWidths(t, nil, b)
	checkWidths(t, nil, nil)
	first, second := Solve(nil, nil), Solve(nil, nil)
	if first == nil || second == nil {
		t.Fatal("missing empty result")
	}
	first.SetInt64(42)
	if second.Sign() != 0 {
		t.Fatal("shared zero result")
	}
}

func TestAnalyticCoverage(t *testing.T) {
	// Opposite widths give a squared difference of four trillion per pair.
	// Half of the ordered pairs in the balanced self join cross the signs.
	for _, n := range []int{2048, 2050, 16384} {
		left, right := make([]Row, n), make([]Row, n)
		for i := range left {
			left[i] = Row{1, -900000, 7, -1000000}
			right[i] = Row{1, -900000, 7, 1000000}
		}
		pairs := big.NewInt(int64(n) * int64(n))
		want := new(big.Int).Mul(pairs, big.NewInt(4000000000000))
		got := Solve(left, right)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("opposite widths at %d gave %v, want %v", n, got, want)
		}
		if zero := Solve(left, right[:0]); zero == nil || zero.Sign() != 0 {
			t.Fatal("expected zero for empty right input")
		}
		// Identical extreme widths give zero after potentially large products.
		if zero := Solve(left, left); zero == nil || zero.Sign() != 0 {
			t.Fatal("expected exact cancellation")
		}
		copy(left[n/2:], right[n/2:])
		twin := append([]Row(nil), left...)
		want.Rsh(want, 1)
		got = Solve(left, twin)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("balanced self join at %d gave %v, want %v", n, got, want)
		}
		if n == 2050 {
			// Exercise an exact large group and a small group in one result.
			combined := append(left, Row{0, 800001, 0, -3}, Row{0, 800001, 0, 2})
			want.Add(want, big.NewInt(50))
			got = Solve(combined, combined)
			if got == nil || got.Cmp(want) != 0 {
				t.Fatalf("mixed group sizes gave %v, want %v", got, want)
			}
		}
	}
}
