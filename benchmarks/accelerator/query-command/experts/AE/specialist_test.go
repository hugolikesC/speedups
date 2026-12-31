package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Direct pair evaluation, including the subtractions, uses unbounded integers.
func pairOracle(left, right []Row) *big.Int {
	if len(left)*len(right) > 4096 {
		panic("tiny pair oracle limit")
	}
	sum := new(big.Int)
	for _, a := range left {
		for _, b := range right {
			if a[1] != b[0] {
				continue
			}
			u := new(big.Int).Sub(big.NewInt(a[3]), big.NewInt(a[2]))
			v := new(big.Int).Sub(big.NewInt(b[3]), big.NewInt(b[2]))
			sum.Add(sum, new(big.Int).Mul(u, v))
		}
	}
	return sum
}

func comparePairs(t *testing.T, id int, left, right []Row) {
	t.Helper()
	beforeLeft := append([]Row(nil), left...)
	beforeRight := append([]Row(nil), right...)
	want := pairOracle(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("case %d got %v, expected %v", id, got, want)
	}
	for i, row := range beforeLeft {
		if row != left[i] {
			t.Fatalf("case %d changed left input", id)
		}
	}
	for i, row := range beforeRight {
		if row != right[i] {
			t.Fatalf("case %d changed right input", id)
		}
	}
}

func testRows(r *rand.Rand, n int) []Row {
	rows := make([]Row, n)
	for i := range rows {
		for k := range rows[i] {
			switch r.Intn(8) {
			case 0:
				rows[i][k] = -1000000
			case 1:
				rows[i][k] = 1000000
			case 2:
				rows[i][k] = 0
			default:
				rows[i][k] = int64(r.Intn(2000001)) - 1000000
			}
		}
	}
	return rows
}

func TestDirectedWalks(t *testing.T) {
	left := []Row{{5, -7, 12, 20}, {30, -7, 4, -1}, {5, -7, 12, 20}, {9, 200, 22, 22}}
	right := []Row{{-7, 19, 100, 90}, {-7, 14, 4, 13}, {5, -7, 0, 1000}, {200, 2, 3, 10}}
	// The two groups contribute (8-5+8)*(-10+9) and zero.
	got := Solve(left, right)
	if got == nil || got.Cmp(big.NewInt(-11)) != 0 {
		t.Fatalf("wrong direction %v", got)
	}
	comparePairs(t, 0, right, left)
	comparePairs(t, 1, left, left)
	comparePairs(t, 2, left, append([]Row(nil), left...))
	a, b := Solve(nil, left), Solve(right, nil)
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("empty result")
	}
	a.SetInt64(7)
	if b.Sign() != 0 {
		t.Fatal("shared zero")
	}
}

func TestRandomWalks(t *testing.T) {
	rng := rand.New(rand.NewSource(51603))
	scattered := [...]int64{-1000000, -41000, -9, 0, 17, 88555, 1000000}
	for test := 0; test < 360; test++ {
		left := testRows(rng, 1+rng.Intn(24))
		right := testRows(rng, 1+rng.Intn(27))
		switch test % 10 {
		case 0:
			left = nil
		case 1:
			for i := range left {
				left[i][1] = -27
			}
			for i := range right {
				right[i][0] = -27
			}
		case 2:
			for i := range left {
				left[i][1] = int64(i*7001 - 30000)
			}
			for i := range right {
				right[i][0] = int64((len(right)-1-i)*7001 - 30000)
			}
		case 3:
			for i := range left {
				left[i][0] = int64(rng.Intn(5) - 3)
				left[i][1] = int64(rng.Intn(5) - 3)
			}
			right = append([]Row(nil), left...)
		case 4:
			for i := range left {
				left[i][1] = int64(rng.Intn(6) - 4)
			}
			for i := range right {
				right[i][0] = int64(rng.Intn(9) - 6)
			}
			left = append(left, left[0])
			right = append(right, right[0])
		case 5:
			for i := range left {
				left[i][1] = scattered[rng.Intn(len(scattered))]
			}
			for i := range right {
				right[i][0] = scattered[rng.Intn(len(scattered))]
			}
		case 6:
			for i := range left {
				left[i][1] = -1000000
			}
			for i := range right {
				right[i][0] = 1000000
			}
		case 7:
			left = left[:1]
			right[0][0] = left[0][1]
		case 8:
			for i := range left {
				left[i][3] = left[i][2]
			}
		}
		comparePairs(t, 2*test, left, right)
		comparePairs(t, 2*test+1, right, left)
	}
}

func TestPlanBoundaries(t *testing.T) {
	// Eight by eight is the last tiny job. Increasing the other length
	// triggers grouping. Inclusive spans 16 and 17 straddle the array limit.
	for _, span := range []int64{16, 17} {
		left := make([]Row, 8)
		for i := range left {
			left[i] = Row{900, -9, int64(i), -11}
		}
		left[7][1] = -9 + span - 1
		right := make([]Row, 9)
		for i, k := range []int64{-10, -9, -8, 5, 6, 7, 8, -9, -9} {
			right[i] = Row{k, 901, -3, int64(i) + 2}
		}
		comparePairs(t, 1, left, right[:8])
		comparePairs(t, 2, left, right)
		// Exchange the key fields to preserve matches when input order flips.
		for i := range left {
			left[i][0], left[i][1] = left[i][1], left[i][0]
		}
		for i := range right {
			right[i][0], right[i][1] = right[i][1], right[i][0]
		}
		comparePairs(t, 3, right, left)
	}
}

func TestLargeSignedTotals(t *testing.T) {
	// Three layouts exercise a single key, neighboring keys and distant keys.
	// Every matching pair contributes exactly four trillion squared bytes.
	const n = 2048
	const key int64 = -1000000
	for _, other := range []int64{key, key + 1, 1000000} {
		left, right := make([]Row, n), make([]Row, n)
		for i := 0; i < n; i++ {
			left[i] = Row{7, key, -1000000, 1000000}
			right[i] = Row{key, 19, -1000000, 1000000}
		}
		left[n-1][1], right[n-1][0] = other, other
		count := int64((n-1)*(n-1) + 1)
		if key == other {
			count = n * n
		}
		want := new(big.Int).Mul(big.NewInt(count), big.NewInt(4000000000000))
		if want.IsInt64() {
			t.Fatal("test must exceed signed 64-bit range")
		}
		got := Solve(left, right)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("large positive got %v, expected %v", got, want)
		}
		for i := range right {
			right[i][2], right[i][3] = 1000000, -1000000
		}
		want.Neg(want)
		got = Solve(left, right)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("large negative got %v, expected %v", got, want)
		}

		// An overflowing positive prefix cancels completely. One last
		// change of one byte leaves only the selected group's delta sum.
		mixed := make([]Row, 2*n+1)
		for i := 0; i < n; i++ {
			mixed[i] = Row{key, 2, -1000000, 1000000}
			mixed[n+i] = Row{key, 0, 1000000, -1000000}
		}
		mixed[2*n] = Row{other, 0, 0, 1}
		residual := int64(2000000)
		if key == other {
			residual *= n
		}
		got = Solve(left, mixed)
		if got == nil || got.Cmp(big.NewInt(residual)) != 0 {
			t.Fatalf("cancellation left %v, expected %d", got, residual)
		}
	}
}
