package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Evaluate the ordered pair expression literally on small fixtures.
func bqPairs(left, right []Row) *big.Int {
	sum := new(big.Int)
	var incoming, outgoing, product big.Int
	for _, arrival := range left {
		for _, departure := range right {
			if arrival[0] == departure[0] {
				incoming.SetInt64(arrival[3])
				outgoing.SetInt64(departure[2])
				product.Mul(&incoming, &outgoing)
				sum.Add(sum, &product)
			}
		}
	}
	return sum
}

func bqCheck(t *testing.T, left, right []Row) {
	t.Helper()
	a := append([]Row(nil), left...)
	b := append([]Row(nil), right...)
	want := bqPairs(a, b)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("left %v right %v got %v want %v", a, b, got, want)
	}
	for i, r := range a {
		if left[i] != r {
			t.Fatalf("left row %d changed", i)
		}
	}
	for i, r := range b {
		if right[i] != r {
			t.Fatalf("right row %d changed", i)
		}
	}
}

func TestBQDirections(t *testing.T) {
	a := []Row{{-4, 1000000, -25, 4}, {5, 19, 11, 1}, {-4, 0, 17, -2}, {99, 8, 7, 3}}
	b := []Row{{5, 1, -5, 2}, {-4, -9, 6, 0}, {-4, -9, 6, 0}}
	// The two matching folders contribute 2*12 and 1*(-5).
	got := Solve(a, b)
	if got == nil || got.Cmp(big.NewInt(19)) != 0 {
		t.Fatalf("wrong ordered result %v", got)
	}
	bqCheck(t, a, b)
	bqCheck(t, b, a)
	bqCheck(t, a, a)
	bqCheck(t, a, append([]Row(nil), a...))
	bqCheck(t, []Row{{-3, 0, 2, -4}}, []Row{{-3, 0, 2, -4}})
	bqCheck(t, []Row{{-2, 1, 0, 2}, {-2, 1, 0, -2}}, b)
	bqCheck(t, nil, b)
	bqCheck(t, a, nil)
	z1, z2 := Solve(nil, nil), Solve(a, []Row{{8, 1, 2, 3}})
	if z1 == nil || z2 == nil || z1.Sign() != 0 || z2.Sign() != 0 {
		t.Fatal("missing zero result")
	}
	z1.SetInt64(5)
	if z2.Sign() != 0 || Solve(nil, nil).Sign() != 0 {
		t.Fatal("zero results share storage")
	}
}

func bqRandomRows(r *rand.Rand, n int) []Row {
	rows := make([]Row, n)
	for i := range rows {
		rows[i][0] = int64(r.Intn(9) - 4)
		for j := 1; j < 4; j++ {
			switch r.Intn(6) {
			case 0:
				rows[i][j] = -1000000
			case 1:
				rows[i][j] = 1000000
			case 2:
				rows[i][j] = 0
			default:
				rows[i][j] = int64(r.Intn(2000001) - 1000000)
			}
		}
	}
	return rows
}

func TestBQSmallPairs(t *testing.T) {
	r := rand.New(rand.NewSource(804313))
	for trial := 0; trial < 384; trial++ {
		a := bqRandomRows(r, 1+r.Intn(13))
		b := bqRandomRows(r, 1+r.Intn(13))
		switch trial % 8 {
		case 0:
			if trial%16 == 0 {
				a = nil
			} else {
				b = nil
			}
		case 1:
			for i := range a {
				a[i][0] = -1000000
			}
			for i := range b {
				b[i][0] = -1000000
			}
		case 2:
			for i := range a {
				a[i][0] = int64(98000*i - 500000)
			}
			for i := range b {
				b[i][0] = int64(98000*(len(b)-1-i) - 500000)
			}
		case 3:
			b = a
		case 4:
			b = append([]Row(nil), a...)
		case 5:
			a = append(a, a[0])
			b = b[:1]
		case 6:
			keys := []int64{-1000000, -70257, 0, 4, 999999, 1000000}
			for i := range a {
				a[i][0] = keys[r.Intn(len(keys))]
			}
			for i := range b {
				b[i][0] = keys[r.Intn(len(keys))]
			}
		}
		bqCheck(t, a, b)
	}
}

func TestBQDenseHoles(t *testing.T) {
	a, b := make([]Row, 17), make([]Row, 22)
	for i := range a {
		a[i] = Row{int64(3*i - 25), 0, -3, 5}
	}
	for i := range b {
		b[i] = Row{int64(2*i - 22), 0, 4, -7}
	}
	// Zero-weight outliers must not index outside the active range.
	a[0] = Row{-1000000, 0, 0, 0}
	a[16] = Row{1000000, 0, 0, 0}
	bqCheck(t, a, b)
	bqCheck(t, b, a)
}

func TestBQLargeAnalytic(t *testing.T) {
	const n = 4608
	a, b := make([]Row, n), make([]Row, n+1)
	for i := range a {
		a[i] = Row{-1000000, -2, 1, 1000000}
		b[i] = Row{-1000000, 3, -1000000, 1}
	}
	// One folder, then two nearby keys, then two distant keys.
	for _, key := range []int64{-1000000, -999999, 1000000} {
		a[n-1][0], b[n-1][0] = key, key
		pairs := int64(n * n)
		if key != -1000000 {
			pairs = int64((n-1)*(n-1) + 1)
		}
		want := new(big.Int).Mul(big.NewInt(pairs), big.NewInt(-1000000000000))
		got := Solve(a, b[:n])
		if got == nil || got.Cmp(want) != 0 || want.IsInt64() {
			t.Fatalf("key %d got %v want %v", key, got, want)
		}
	}
	// The first half alone exceeds int64. Its exact opposite follows.
	// One remaining pair contributes -1000000.
	for i := 0; i < n; i++ {
		b[i][0] = -1000000
		if i < n/2 {
			b[i][2] = 1000000
		}
	}
	b[n] = Row{1000000, 0, -1, 4}
	got := Solve(a, b)
	if got == nil || got.Cmp(big.NewInt(-1000000)) != 0 {
		t.Fatalf("cancellation got %v", got)
	}
}
