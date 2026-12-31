package expert

import (
	"maps"
	"math/big"
	"testing"
)

// Enumerate endpoint choices only on tiny charts. Even at n=16 the
// 18,496 placements consume at most 2,720 units apiece.
func literalBorders(n, across, down, tails int64) int64 {
	if n < 0 || n > 16 {
		panic("literal reference requires a tiny chart")
	}
	var total int64
	for right := int64(0); right < n; right++ {
		for left := int64(0); left <= right; left++ {
			for bottom := int64(0); bottom < n; bottom++ {
				for top := int64(0); top <= bottom; top++ {
					width, height := right-left+1, bottom-top+1
					total += 2*(across*width+down*height) + tails
				}
			}
		}
	}
	return total
}

// Four sums with affine bounds raise the linear summand's degree to at
// most five. Six tiny literal totals determine every Newton coefficient.
func borderDifferences(n, across, down, tails int64) *big.Int {
	var row [6]int64
	for i := range row {
		row[i] = literalBorders(int64(i), across, down, tails)
	}
	total := new(big.Int)
	for order := 0; order < len(row); order++ {
		term := new(big.Int).Binomial(n, int64(order))
		term.Mul(term, big.NewInt(row[0]))
		total.Add(total, term)
		for i := 0; i+order+1 < len(row); i++ {
			row[i] = row[i+1] - row[i]
		}
	}
	return total
}

func requireBorder(t *testing.T, n, across, down, tails int64, want *big.Int) {
	t.Helper()
	params := map[string]int64{"n": n, "across": across, "down": down, "tails": tails}
	before := maps.Clone(params)
	got := Solve(params)
	if !maps.Equal(params, before) {
		t.Fatal("input parameters changed")
	}
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("parameters %v gave %v, expected %v", before, got, want)
	}
	again := Solve(params)
	got.SetInt64(-1)
	if again == nil || again.Cmp(want) != 0 {
		t.Fatal("results from successive calls are not independent")
	}
	if !maps.Equal(params, before) {
		t.Fatal("input parameters changed on repeated call")
	}
}

func TestHandCountedBorders(t *testing.T) {
	// Two rows and two columns give four unit cells, four double cells
	// and one square covering the whole chart.
	for n, want := range []int64{0, 512, 4794, 19920, 57400} {
		requireBorder(t, int64(n), 12, 19, 450, big.NewInt(want))
	}
}

func TestLiteralBorders(t *testing.T) {
	for _, settings := range [][3]int64{
		{10, 10, 400}, {10, 30, 800}, {30, 10, 800}, {17, 24, 550}, {30, 30, 800},
	} {
		a, d, f := settings[0], settings[1], settings[2]
		for n := int64(0); n <= 16; n++ {
			want := big.NewInt(literalBorders(n, a, d, f))
			requireBorder(t, n, a, d, f, want)
		}
	}
}

func TestLargeBorders(t *testing.T) {
	const limit int64 = 1000000000000
	// Six consecutive sizes cover all combinations of parity and division
	// by three. The first group also crosses the machine arithmetic cutoff.
	for _, settings := range [][3]int64{
		{10, 10, 400}, {27, 11, 650}, {30, 30, 800},
	} {
		a, d, f := settings[0], settings[1], settings[2]
		for _, start := range []int64{2998, limit - 5} {
			for n := start; n < start+6; n++ {
				requireBorder(t, n, a, d, f, borderDifferences(n, a, d, f))
			}
		}
	}
}
