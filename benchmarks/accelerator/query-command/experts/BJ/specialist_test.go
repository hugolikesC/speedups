package expert

import (
	"math/big"
	"testing"
)

// Evaluate the original expression directly, without expanding its square.
func pairOracle(left, right []Row) *big.Int {
	var sum, weight, gap, scratch big.Int
	for _, a := range left {
		for _, b := range right {
			weight.SetInt64(2)
			weight.Add(&weight, scratch.SetInt64(a[2]))
			weight.Add(&weight, scratch.SetInt64(b[2]))
			gap.SetInt64(a[3])
			gap.Sub(&gap, scratch.SetInt64(b[3]))
			gap.Mul(&gap, &gap)
			weight.Mul(&weight, &gap)
			sum.Add(&sum, &weight)
		}
	}
	return &sum
}

func checkPairs(t *testing.T, trial int, left, right []Row) {
	t.Helper()
	beforeLeft := append([]Row(nil), left...)
	beforeRight := append([]Row(nil), right...)
	want := pairOracle(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("case %d got %v, want %v with %v and %v", trial, got, want, beforeLeft, beforeRight)
	}
	for i, r := range left {
		if r != beforeLeft[i] {
			t.Fatalf("case %d changed left row %d", trial, i)
		}
	}
	for i, r := range right {
		if r != beforeRight[i] {
			t.Fatalf("case %d changed right row %d", trial, i)
		}
	}
}

func documentRows(trial, side, count int) []Row {
	rows := make([]Row, count)
	for i := range rows {
		v := int64(3701*(trial+1) + 67317*side + 7373*(i+1))
		h := (v*v+93*v+13)%2000001 - 1000000
		x := (37*v+int64(i)*v)%2000001 - 1000000
		id := int64(40*side - i - 1)
		r := Row{id, -id, h, x}
		switch trial % 9 {
		case 0:
			r[0], r[1] = -1000000, 1000000
		case 1:
			// Distinct descending keys and small signed values.
			r[2], r[3] = h%14, x%2027
		case 2:
			r[2], r[3] = 1000000, 1000000
			if side == 1 {
				r[3] = -1000000
			}
		case 3:
			if i > 0 && i%3 != 0 {
				r = rows[i-1]
			}
		case 4:
			r[2] = -1
		case 5:
			r[3] = -1000000
		case 6:
			r[0], r[1] = v%3, -v%5
			r[2], r[3] = h%100, x%5000
		case 7:
			r[2], r[3] = -1000000, 1000000
			if (side+i)%2 == 0 {
				r[3] = -1000000
			}
		}
		rows[i] = r
	}
	return rows
}

func TestDocumentPairs(t *testing.T) {
	for trial := 0; trial < 440; trial++ {
		left := documentRows(trial, 0, (trial*9+5)%17)
		right := documentRows(trial, 1, (trial*7+3)%13)
		switch trial % 11 {
		case 0:
			right = left
		case 1:
			right = append([]Row(nil), left...)
		case 2:
			left, right = right, left
		}
		checkPairs(t, trial, left, right)
	}
}

func TestSignedSubtotals(t *testing.T) {
	// Nine large contributions of either sign cross the spill threshold.
	// Opposite runs cancel, leaving only the final row's weight.
	var left []Row
	for _, h := range []int64{999998, -1000000} {
		for i := 0; i < 9; i++ {
			left = append(left, Row{1, -1, h, 1000000})
		}
	}
	left = append(left, Row{1, -1, 2, 3})
	right := []Row{{1, -1, -1, -4}}
	for n := 0; n <= len(left); n++ {
		checkPairs(t, n, left[:n], right)
		checkPairs(t, n, right, left[:n])
	}
}

func TestFinalCombinationBoundary(t *testing.T) {
	// Two identical pairs with opposite lengths contribute 16 * 10^12 * w.
	// Raising the magnitude of w by one takes the total past each signed limit.
	for i, w := range []int64{576460, 576461, -576460, -576461} {
		doc := Row{7, -5, w - 1, 1000000}
		other := Row{7, -5, w - 1, -1000000}
		checkPairs(t, i, []Row{doc, doc}, []Row{other})
	}
}

func TestAnalyticDocumentTotal(t *testing.T) {
	// Every pair has weight 2000002 and a gap of 2000000 lines.
	const n, m = 16384, 257
	left, right := make([]Row, n), make([]Row, m)
	for i := range left {
		left[i] = Row{-1, -1, 1000000, 1000000}
	}
	for i := range right {
		right[i] = Row{-1, -1, 1000000, -1000000}
	}
	want := big.NewInt(2000002)
	for _, factor := range []int64{2000000, 2000000, n, m} {
		want.Mul(want, big.NewInt(factor))
	}
	if got := Solve(left, right); got == nil || got.Cmp(want) != 0 {
		t.Fatalf("large repeated rows gave %v, want %v", got, want)
	}
	// The same large moments cancel exactly when all lengths coincide.
	for i := range right {
		right[i][3] = 1000000
	}
	if got := Solve(left, right); got == nil || got.Sign() != 0 {
		t.Fatalf("equal lengths gave %v", got)
	}
}

func TestFreshZero(t *testing.T) {
	rows := []Row{{3, -9, 2, 7}}
	a, b := Solve(nil, rows), Solve(rows, nil)
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("empty input needs a non-nil zero")
	}
	a.SetInt64(37)
	if b.Sign() != 0 {
		t.Fatal("results share mutable storage")
	}
}
