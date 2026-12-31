package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Evaluate every ordered pair on small inputs without sorting or projection.
func bhPairs(left, right []Row) *big.Int {
	result := new(big.Int)
	var x, y, gap big.Int
	for _, a := range left {
		x.SetInt64(a[3])
		for _, b := range right {
			y.SetInt64(b[3])
			if x.Cmp(&y) < 0 {
				gap.Sub(&y, &x)
				result.Add(result, &gap)
			}
		}
	}
	return result
}

func bhVerify(t *testing.T, left, right []Row) {
	t.Helper()
	originalLeft := append([]Row(nil), left...)
	originalRight := append([]Row(nil), right...)
	want := bhPairs(left, right)
	answer := Solve(left, right)
	if answer == nil || answer.Cmp(want) != 0 {
		t.Fatalf("got %v, want %v for %v and %v", answer, want, left, right)
	}
	for i, row := range left {
		if row != originalLeft[i] {
			t.Fatal("changed first input")
		}
	}
	for i, row := range right {
		if row != originalRight[i] {
			t.Fatal("changed second input")
		}
	}
}

func TestBHIndependentTables(t *testing.T) {
	rng := rand.New(rand.NewSource(91712))
	extremes := [...]int64{-1000000, -999999, -1, 0, 1, 999999, 1000000}
	makeRows := func(n, mode int) []Row {
		rows := make([]Row, n)
		for i := range rows {
			var x int64
			switch mode {
			case 0:
				x = int64(rng.Intn(13) - 6)
			case 1:
				x = int64(rng.Intn(2000001) - 1000000)
			case 2:
				x = -27
			case 3:
				x = extremes[rng.Intn(len(extremes))]
			case 4:
				x = int64(i*54001 - 810000)
			default:
				x = int64(i - 8)
			}
			rows[i] = Row{int64(rng.Intn(4) - 2), -1000000, int64(i), x}
			if mode == 0 && i > 0 && i%3 == 0 {
				rows[i] = rows[i-1]
			}
		}
		rng.Shuffle(n, func(i, j int) { rows[i], rows[j] = rows[j], rows[i] })
		return rows
	}

	for trial := 0; trial < 360; trial++ {
		a := makeRows(rng.Intn(32), trial%6)
		b := makeRows(rng.Intn(32), trial%6)
		if trial%13 == 0 {
			b = nil
		} else if trial%11 == 0 {
			a = nil
		}
		bhVerify(t, a, b)
		bhVerify(t, b, a)
		bhVerify(t, a, a)
		copyA := append([]Row(nil), a...)
		for i := range copyA {
			copyA[i][1] = 1000000
		}
		bhVerify(t, a, copyA)
	}
}

func TestBHThresholds(t *testing.T) {
	for _, width := range []int64{0, 1, 47, 48, 49, 2000000} {
		low := int64(-1000000)
		high := low + width
		left := make([]Row, 12)
		right := make([]Row, 19)
		for i := range left {
			left[i][3] = low + int64(i)*width/11
		}
		for i := range right {
			right[i][3] = int64(i - 9)
		}
		right[0][3], right[1][3] = low, high
		right[2][3], right[3][3] = low+1, 1000000
		bhVerify(t, left, right)
		bhVerify(t, right, left)
		bhVerify(t, left, append([]Row(nil), left...))
		// A single late mismatch must disable the equal-column shortcut.
		changed := append([]Row(nil), left...)
		changed[11][3] = low
		if width == 0 {
			changed[11][3] = low + 1
		}
		bhVerify(t, left, changed)
		bhVerify(t, changed, left)
		shuffled := append([]Row(nil), left...)
		shuffled[0], shuffled[11] = shuffled[11], shuffled[0]
		bhVerify(t, left, shuffled)
	}
	bhVerify(t, []Row{{0, 0, 0, 1}}, []Row{{0, 0, 0, -1}, {0, 0, 0, 10}})
	a, b := Solve(nil, nil), Solve(nil, nil)
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("expected exact zeros")
	}
	a.SetInt64(5)
	if b.Sign() != 0 {
		t.Fatal("zero results share mutable storage")
	}
}

func TestBHFullSize(t *testing.T) {
	const n = 16384
	left, right := make([]Row, n), make([]Row, n)
	for i := range left {
		left[i][3], right[i][3] = -1000000, 1000000
	}
	want := new(big.Int).Lsh(big.NewInt(2000000), 28)
	if got := Solve(left, right); got == nil || got.Cmp(want) != 0 {
		t.Fatalf("extreme gap total got %v, want %v", got, want)
	}
	if got := Solve(right, left); got == nil || got.Sign() != 0 {
		t.Fatalf("reverse total got %v, want zero", got)
	}
	// Equally spaced counts have sum of gaps n*(n*n-1)/6.
	for i := range left {
		x := int64(i - n/2)
		left[i], right[i] = Row{0, 1, 2, x}, Row{-1, 3, 4, x}
	}
	want.SetInt64(int64(n) * (n*n - 1) / 6)
	if got := Solve(left, right); got == nil || got.Cmp(want) != 0 {
		t.Fatalf("unit spacing got %v, want %v", got, want)
	}
	// Only low-to-high pairs contribute, regardless of input order.
	for i := range left {
		x := int64(1000000)
		if i%2 == 0 {
			x = -x
		}
		left[i][3], right[i][3] = x, -x
	}
	want.Lsh(big.NewInt(2000000), 26)
	for _, other := range [][]Row{left, right} {
		if got := Solve(left, other); got == nil || got.Cmp(want) != 0 {
			t.Fatalf("two extreme levels got %v, want %v", got, want)
		}
	}
}
