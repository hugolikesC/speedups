package expert

import (
	"math/big"
	"testing"
)

// Evaluate the original nested loops directly, including every diagonal pair.
func crPairs(left, right []Row) *big.Int {
	sum := new(big.Int)
	var a, b, product big.Int
	for _, x := range left {
		for _, y := range right {
			if x[0] == y[0] {
				product.Mul(a.SetInt64(x[3]), b.SetInt64(y[3]))
				sum.Add(sum, &product)
			}
		}
	}
	return sum
}

func crCheck(t *testing.T, id int, left, right []Row) {
	t.Helper()
	a, b := append([]Row(nil), left...), append([]Row(nil), right...)
	want := crPairs(a, b)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("case %d got %v, want %v for %v and %v", id, got, want, a, b)
	}
	for i := range a {
		if a[i] != left[i] {
			t.Fatalf("case %d changed left row %d", id, i)
		}
	}
	for i := range b {
		if b[i] != right[i] {
			t.Fatalf("case %d changed right row %d", id, i)
		}
	}
}

func crTable(n, side, mode int) []Row {
	weights := [...]int64{-1000000, 1000000, -31, 13, 0, 7, -2, 991, -413}
	keys := [...]int64{1000000, -7, 0, -1000000, 1, -7, 1000000}
	rows := make([]Row, n)
	for i := range rows {
		j := 5*i + 3*side + n
		key := keys[j%len(keys)]
		switch mode {
		case 0:
			key = -1000000
		case 1:
			key = int64(n-1-i) - 9 // distinct in each table
		case 2:
			key = int64(j%6) - 3
		case 3:
			key = int64(200*side - i) // disjoint
		case 4:
			key = 1000000 - int64(j%4)
		case 5:
			key = int64((7*i+side)%11) - 5
		}
		rows[i] = Row{key, weights[(j+1)%len(weights)], int64(10*side - i), weights[j%len(weights)]}
		if mode == 5 && i%3 == 1 {
			rows[i] = rows[i-1]
		}
	}
	return rows
}

func TestSmallTables(t *testing.T) {
	for m := 0; m < 16; m++ {
		for n := 0; n < 21; n++ {
			mode := (3*m + n) % 7
			crCheck(t, 21*m+n, crTable(m, 0, mode), crTable(n, 1, mode))
		}
	}
}

func TestIndependentBindings(t *testing.T) {
	for mode := 0; mode < 7; mode++ {
		rows := crTable(15, 0, mode)
		copyRows := append([]Row(nil), rows...)
		crCheck(t, 3*mode, rows, rows)
		crCheck(t, 3*mode+1, rows, copyRows)
		copyRows[0][3] = -copyRows[0][3]
		copyRows[1][3] = 81
		crCheck(t, 3*mode+2, rows, copyRows)
	}
	// Cover both sides of the small-array and proportional allocation limits.
	for _, width := range []int{64, 65, 127, 128, 129} {
		a, b := crTable(64, 0, 2), crTable(70, 1, 2)
		a[0][0], a[1][0] = -31, int64(width-32)
		b[0][0], b[1][0] = -32, int64(width-31)
		b[2][0], b[3][0] = a[0][0], a[1][0]
		crCheck(t, width, a, b)
	}
}

func TestLargeTotals(t *testing.T) {
	const n = 16384
	left, right := make([]Row, n), make([]Row, n)
	for i := range left {
		left[i] = Row{-1000000, 0, 1, 1000000}
		right[i] = Row{-1000000, 1, 0, -1000000}
	}
	// Only one directory is shared. Its two independently known totals
	// determine the answer without visiting any of the n*n pairs.
	check := func(a, b int64) {
		t.Helper()
		want := new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
		got := Solve(left, right)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("directory totals %d and %d gave %v, want %v", a, b, got, want)
		}
	}
	check(n*1000000, -n*1000000)
	population := big.NewInt(n * 1000000)
	square := new(big.Int).Mul(population, population)
	if got := Solve(left, left); got == nil || got.Cmp(square) != 0 {
		t.Fatalf("self join gave %v, want %v", got, square)
	}
	left[n-1][0] = -999999
	check((n-1)*1000000, -n*1000000)
	left[n-1][0] = 1000000
	check((n-1)*1000000, -n*1000000)
	// The positive prefix alone exceeds signed 64 bits. All but one
	// incoming link on the right cancels in the final sum.
	for i := 0; i < n/2; i++ {
		right[i][3] = 1000000
	}
	right[n-1][3] = -999999
	check((n-1)*1000000, 1)
}

func TestFreshZero(t *testing.T) {
	a := Solve(nil, nil)
	if a == nil || a.Sign() != 0 {
		t.Fatal("empty result must be zero")
	}
	a.SetInt64(7)
	b := Solve([]Row{{1, 0, 0, 42}}, []Row{{2, 0, 0, 42}})
	if b == nil || b.Sign() != 0 || a.Int64() != 7 {
		t.Fatal("separate calls must return independent results")
	}
}
