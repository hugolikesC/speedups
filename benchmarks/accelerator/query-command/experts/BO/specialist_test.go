package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Evaluate each matching physical pair using the original expression.
func boPairs(folders, traffic []Row) *big.Int {
	var total, factor, term big.Int
	one := big.NewInt(1)
	for _, folder := range folders {
		for _, page := range traffic {
			if page[0] == folder[0] {
				factor.SetInt64(folder[1])
				factor.Sub(&factor, one)
				term.SetInt64(page[2])
				term.Mul(&term, &factor)
				total.Add(&total, &term)
			}
		}
	}
	return &total
}

func boCompare(t *testing.T, trial int, left, right []Row) {
	t.Helper()
	l := append([]Row(nil), left...)
	r := append([]Row(nil), right...)
	want := boPairs(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("trial %d got %v, want %v for folders %v and traffic %v", trial, got, want, l, r)
	}
	for i := range l {
		if l[i] != left[i] {
			t.Fatalf("trial %d changed folder %d", trial, i)
		}
	}
	for i := range r {
		if r[i] != right[i] {
			t.Fatalf("trial %d changed traffic row %d", trial, i)
		}
	}
}

func TestBODirectoryPairs(t *testing.T) {
	random := rand.New(rand.NewSource(391107))
	limits := []int64{-1000000, -1, 0, 1, 1000000}
	for trial := 0; trial < 360; trial++ {
		mode := trial % 10
		makeRows := func(n, side int) []Row {
			rows := make([]Row, n)
			for i := range rows {
				for f := 1; f < 4; f++ {
					if random.Intn(2) == 0 {
						rows[i][f] = limits[random.Intn(len(limits))]
					} else {
						rows[i][f] = int64(random.Intn(2000001)) - 1000000
					}
				}
				switch mode {
				case 1:
					rows[i][0] = -1000000
				case 2:
					rows[i][0] = int64(i - 9)
				case 3:
					rows[i][0] = int64(random.Intn(5) - 3)
					if i > 0 && i%3 == 0 {
						rows[i] = rows[i-1]
					}
				case 4:
					rows[i][0] = limits[random.Intn(len(limits))]
				case 7:
					rows[i][0] = int64(2*i + side)
				case 8:
					rows[i][0] = int64(999980 + 2*random.Intn(11))
				case 9:
					rows[i][0] = int64(60000*i - 700000)
				default:
					rows[i][0] = int64(random.Intn(3) - 1)
				}
			}
			random.Shuffle(n, func(i, j int) { rows[i], rows[j] = rows[j], rows[i] })
			return rows
		}
		left := makeRows(1+random.Intn(12), 0)
		right := makeRows(13+random.Intn(8), 1)
		switch mode {
		case 0:
			left = nil
			if trial%20 == 0 {
				right = []Row{}
			}
		case 5:
			right = left
		case 6:
			left = append([]Row(nil), right...)
		}
		boCompare(t, trial, left, right)
		boCompare(t, trial, right, left)
	}
}

func TestBORepeatedDirectory(t *testing.T) {
	folders := []Row{{-4, 4, 7}, {-4, -1}, {3, -2}, {100, 1}}
	traffic := []Row{{-4, 99, 5}, {-4, -17, -2}, {-4, 99, 5}, {3, 0, 7}, {100, 0, 1000000}, {99, 0, 11}}
	// Directory -4 contributes (3-2)*(5-2+5) and directory 3 contributes -21.
	saved := Solve(folders, traffic)
	again := Solve(folders, traffic)
	if saved == nil || again == nil || again.Cmp(big.NewInt(-13)) != 0 {
		t.Fatalf("unexpected directory totals %v and %v", saved, again)
	}
	again.SetInt64(0)
	if saved.Cmp(big.NewInt(-13)) != 0 {
		t.Fatal("a later result shared the earlier answer")
	}
	a, b := Solve(nil, traffic), Solve(folders, nil)
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("empty inputs need non-nil zero results")
	}
	a.SetInt64(1)
	if b.Sign() != 0 {
		t.Fatal("empty results shared state")
	}
}

func TestBOWideDirectoryTotals(t *testing.T) {
	const n = 6400
	folders := make([]Row, n, n+1)
	traffic := make([]Row, n)
	// One directory, two nearby directories, a larger dense span and a
	// sparse pair. Each half alone can exceed the signed 64-bit limit.
	for _, gap := range []int64{0, 1, 64, 2000000} {
		for i := 0; i < n; i++ {
			key := int64(-1000000)
			if i >= n/2 {
				key += gap
			}
			folders[i] = Row{key, -1000000, 71, -3}
			traffic[i] = Row{key, 17, 1000000, 29}
		}
		matches := int64(n / 2)
		if gap == 0 {
			matches = n
		}
		check := func(want *big.Int) {
			t.Helper()
			// The extra unmatched folder forces the other grouping direction.
			for _, left := range [][]Row{folders, append(folders, Row{0, 5})} {
				got := Solve(left, traffic)
				if got == nil || got.Cmp(want) != 0 {
					t.Fatalf("gap %d with %d folders got %v, want %v", gap, len(left), got, want)
				}
			}
		}
		weight := big.NewInt(-1000001 * matches)
		check(new(big.Int).Mul(weight, big.NewInt(n*1000000)))
		for i := n / 2; i < n; i++ {
			traffic[i][2] = -1000000
		}
		check(new(big.Int))
		traffic[n-1][2]++
		check(weight)
	}

	// One exceptional folder keeps two keys in the index. Each nonzero
	// traffic row now contributes almost the largest possible amount.
	const perPage = (n - 1) * 1000001 * 1000000
	const lastFit = (1<<63 - 1) / perPage
	for i := 0; i < n; i++ {
		folders[i] = Row{-1, -1000000}
		traffic[i] = Row{-1, 0, 0}
	}
	folders[0][0] = 1
	for i := 0; i <= lastFit; i++ {
		traffic[i][2] = -1000000
		if i+1 >= lastFit {
			want := new(big.Int).Mul(big.NewInt(perPage), big.NewInt(int64(i+1)))
			got := Solve(folders, traffic)
			if got == nil || got.Cmp(want) != 0 {
				t.Fatalf("with %d nonzero pages got %v, want %v", i+1, got, want)
			}
		}
	}
}
