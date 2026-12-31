package expert

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// Evaluate the original strict comparison and price every qualifying pair
// separately. No ordering, counting or fixed-width accumulation is used.
func pairReviewSeconds(left, right []Row) *big.Int {
	total := new(big.Int)
	three := big.NewInt(3)
	var candidate, reference, seconds big.Int
	for _, a := range left {
		candidate.SetInt64(a[3])
		for _, b := range right {
			reference.SetInt64(b[3])
			if candidate.Cmp(&reference) > 0 {
				seconds.Sub(&candidate, &reference)
				seconds.Mul(&seconds, three)
				total.Add(total, &seconds)
			}
		}
	}
	return total
}

func verifyPages(t *testing.T, id int, left, right []Row) {
	t.Helper()
	beforeL, beforeR := slices.Clone(left), slices.Clone(right)
	want := pairReviewSeconds(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("case %d with sizes %d and %d got %v, want %v", id, len(left), len(right), got, want)
	}
	if !slices.Equal(left, beforeL) || !slices.Equal(right, beforeR) {
		t.Fatalf("case %d changed an input", id)
	}
}

func TestReviewLengths(t *testing.T) {
	rng := rand.New(rand.NewSource(88441))
	rows := func(n int) []Row {
		result := make([]Row, n)
		for i := range result {
			for j := range result[i] {
				result[i][j] = int64(rng.Intn(2000001) - 1000000)
			}
		}
		return result
	}
	for id := 0; id < 420; id++ {
		left, right := rows(14+rng.Intn(19)), rows(15+rng.Intn(23))
		switch id % 14 {
		case 0:
			if id%28 == 0 {
				left = nil
			} else {
				right = right[:0]
			}
		case 1:
			for i := range left {
				left[i][3] = -1000000
			}
			for i := range right {
				right[i][3] = -1000000
			}
		case 2:
			for i := range left {
				left[i][3] = int64(2*i - 30)
			}
			for i := range right {
				right[i][3] = int64(2*i - 31)
			}
		case 3:
			for i := range left {
				left[i][3] = int64(rng.Intn(13) - 6)
			}
			for i := range right {
				right[i][3] = int64(rng.Intn(11) - 8)
			}
		case 4:
			right = left
		case 5:
			right = slices.Clone(left)
			for i := range right {
				right[i][0] = -right[i][0]
			}
		case 6:
			for i := range left {
				left[i][3] = 1000000
			}
			right[0][3] = -1000000
		case 7:
			for i := range right {
				right[i][3] = 0
			}
			left[0][3], left[1][3] = -1000000, 1000000
		case 8:
			for i := range left {
				left[i][3] = -4
			}
			right[0][3], right[1][3] = -5, 0
		case 9:
			for i := range left {
				left[i] = left[i%3]
			}
			for i := range right {
				right[i] = right[i%4]
			}
		case 10:
			left, right = left[:rng.Intn(6)], right[:rng.Intn(6)]
		case 11:
			left[0][3], left[1][3] = -1000000, 1000000
			right[0][3], right[1][3] = 1000000, -1000000
		case 12:
			for i := range left {
				left[i][3] = int64(-i)
			}
			for i := range right {
				right[i][3] = int64(i)
			}
		case 13:
			// Leave the two independent signed tables unsorted.
		}
		verifyPages(t, id, left, right)
		verifyPages(t, -id-1, right, left)
	}
}

func TestReviewOrderingBoundaries(t *testing.T) {
	// Cross the tiny-pair, stack histogram and radix thresholds.
	for id, s := range [][3]int{
		{8, 16, 249}, {8, 17, 249}, {130, 130, 512}, {130, 130, 513},
		{130, 130, 520}, {130, 130, 521}, {255, 257, 2000001},
		{256, 257, 2000001}, {257, 257, 2000001}, {513, 513, 2000001},
		{18, 521, 1048577}, {12, 540, 2049},
	} {
		left, right := make([]Row, s[0]), make([]Row, s[1])
		for i := range left {
			left[i][3] = int64((i*3571)%s[2] - 1000000)
		}
		for i := range right {
			right[i][3] = int64((i*9721)%s[2] - 1000000)
		}
		left[0][3], left[1][3] = -1000000, int64(s[2]-1000001)
		right[0][3], right[1][3] = left[1][3], left[0][3]
		verifyPages(t, id, left, right)
		if len(left) == len(right) {
			verifyPages(t, id, slices.Clone(left), left)
			right = slices.Clone(left)
			last := &right[len(right)-1][3]
			if *last < 0 {
				*last++
			} else {
				*last--
			}
			verifyPages(t, id, left, right)
		}
	}
}

func TestReviewLargeExact(t *testing.T) {
	const n = 16384
	left, right := make([]Row, n), make([]Row, n)
	check := func(count, gap int64) {
		t.Helper()
		want := big.NewInt(count)
		want.Mul(want, big.NewInt(count))
		want.Mul(want, big.NewInt(gap))
		want.Mul(want, big.NewInt(3))
		if got := Solve(left, right); got == nil || got.Cmp(want) != 0 {
			t.Fatalf("got %v, want %v", got, want)
		}
	}
	for _, hi := range []int64{1000000, 48576, -999986} {
		for i := range left {
			left[i][3], right[i][3] = hi, -1000000
		}
		check(n, hi+1000000)
		// Only the n-1 long candidates and n-1 short references qualify.
		// The middle gap is 2^20, so all 32768 low radix digits coincide.
		left[0][3], right[0][3] = -1000000, hi
		check(n-1, hi+1000000)
		// Matching line counts, different metadata and two large tie groups.
		for i := range left {
			value := hi
			if i%2 == 0 {
				value = -1000000
			}
			left[i][3], right[i][3] = value, value
			right[i][0] = int64(i + 1)
		}
		check(n/2, hi+1000000)
	}
}

func TestIndependentEmptyAnswers(t *testing.T) {
	first, second := Solve(nil, nil), Solve(nil, nil)
	if first == nil || second == nil || first.Sign() != 0 || second.Sign() != 0 {
		t.Fatal("empty inputs must return zero integers")
	}
	first.SetInt64(1)
	if second.Sign() != 0 {
		t.Fatal("answers share storage")
	}
}
