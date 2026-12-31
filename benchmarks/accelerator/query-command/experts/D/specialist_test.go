package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Evaluate every pair independently, including repeated physical rows.
func pairSum(folders, lengths []Row) *big.Int {
	var count, size, term, total big.Int
	for _, folder := range folders {
		count.SetInt64(folder[1])
		for _, link := range lengths {
			size.SetInt64(link[3])
			term.Mul(&count, &size)
			total.Add(&total, &term)
		}
	}
	return &total
}

func checkAnswer(t *testing.T, left, right []Row, want *big.Int) {
	t.Helper()
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("sizes %d and %d got %v, want %v", len(left), len(right), got, want)
	}
}

func TestFieldOrder(t *testing.T) {
	folders := []Row{{64, 2, -300, 1000000}, {64, -3, 0, 17}, {91, 5, 8, -6}}
	lengths := []Row{{11, 43, 99, 7}, {11, 43, 99, 7}, {61, 11, -5, -2}}
	checkAnswer(t, folders, lengths, big.NewInt(48))
	checkAnswer(t, lengths, folders, pairSum(lengths, folders))
	checkAnswer(t, folders, folders, pairSum(folders, folders))
	checkAnswer(t, nil, lengths, new(big.Int))
	checkAnswer(t, folders, nil, new(big.Int))
	checkAnswer(t, nil, nil, new(big.Int))
	// Returning a mutable shared zero would allow callers to corrupt replies.
	first, second := Solve(nil, lengths), Solve(folders, nil)
	if first == nil || second == nil || first == second {
		t.Fatal("expected separate zero results")
	}
	first.SetInt64(5)
	if second.Sign() != 0 {
		t.Fatal("earlier result changed")
	}
}

func TestIndependentPairs(t *testing.T) {
	rng := rand.New(rand.NewSource(39041))
	fields := []int64{-1000000, -31049, -9, -1, 0, 1, 4, 71039, 1000000}
	rows := func(n int) []Row {
		a := make([]Row, n)
		for i := range a {
			for j := range a[i] {
				a[i][j] = fields[rng.Intn(len(fields))]
			}
		}
		return a
	}
	for trial := 0; trial < 300; trial++ {
		left, right := rows(rng.Intn(10)), rows(rng.Intn(11))
		switch trial % 6 {
		case 0:
			// Independently stored copies of a self join.
			right = append([]Row(nil), left...)
		case 1:
			for i := range left {
				left[i][0] = -99
			}
			for i := range right {
				right[i][0], right[i][1] = 13, -99
			}
		case 2:
			for i := range left {
				left[i][0] = int64(20 - i)
			}
			for i := range right {
				right[i][0], right[i][1] = int64(-11-i), int64(60-i)
			}
		case 3:
			if len(left) > 1 {
				left[1] = left[0]
			}
			if len(right) > 1 {
				right[1] = right[0]
			}
		case 4:
			left = append(left, Row{7, 1000000, 11, 15}, Row{7, -1000000, -11, -15})
		}
		a, b := append([]Row(nil), left...), append([]Row(nil), right...)
		checkAnswer(t, left, right, pairSum(left, right))
		for i := range a {
			if a[i] != left[i] {
				t.Fatal("left changed")
			}
		}
		for i := range b {
			if b[i] != right[i] {
				t.Fatal("right changed")
			}
		}
	}
}

func TestLargestProduct(t *testing.T) {
	const n = 16384
	rows := make([]Row, n)
	for i := range rows {
		rows[i] = Row{3, -1000000, 9, 1000000}
	}
	// There are 2^28 pairs, each worth minus one trillion.
	want := new(big.Int).Lsh(big.NewInt(-1000000000000), 28)
	checkAnswer(t, rows, rows, want)
	for i := range rows {
		rows[i][1] = 1000000
	}
	want.Neg(want)
	checkAnswer(t, rows, rows, want)

	// Cover both sides of the small-product threshold with both signs.
	small := make([]Row, 537)
	for _, sign := range []int64{-1, 1} {
		for i := 0; i < 536; i++ {
			small[i][1] = sign * 1000000
			small[i][3] = small[i][1]
		}
		for _, delta := range []int64{-1, 0, 1} {
			small[536][1] = sign * (870912 + delta)
			small[536][3] = small[536][1]
			value := big.NewInt(sign * ((1 << 29) + delta))
			value.Mul(value, big.NewInt(n*1000000))
			checkAnswer(t, small, rows, value)
			checkAnswer(t, rows, small, value)
		}
	}

	// A huge partial sum of pair values cancels to zero.
	for i := n / 2; i < n; i++ {
		rows[i][1] = -1000000
	}
	checkAnswer(t, rows, rows, new(big.Int))
	for i := n / 2; i < n; i++ {
		rows[i][1], rows[i][3] = 1000000, -1000000
	}
	checkAnswer(t, rows, rows, new(big.Int))
}
