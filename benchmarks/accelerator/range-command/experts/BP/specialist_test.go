package expert

import (
	"maps"
	"math/big"
	"testing"
)

func previewBP(n, width, scale, header int64) map[string]int64 {
	height := 3 * width / 2
	return map[string]int64{
		"n": n, "header": header, "detail": 3 * width * height,
		"thumb": 3 * (width / scale) * (height / scale),
	}
}

func checkBP(t *testing.T, p map[string]int64, want *big.Int) {
	t.Helper()
	before := maps.Clone(p)
	got := Solve(p)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("settings %v gave %v, want %v", before, got, want)
	}
	if !maps.Equal(before, p) {
		t.Fatalf("input changed from %v to %v", before, p)
	}
}

func TestBPHandCounts(t *testing.T) {
	// Each row gives counts of headers, highlighted pages and thumbnails.
	counts := [][3]int64{{0, 0, 0}, {1, 1, 0}, {5, 6, 2}, {15, 21, 12}, {35, 56, 42}}
	for n, row := range counts {
		p := previewBP(int64(n), 256, 4, 32)
		checkBP(t, p, big.NewInt(32*row[0]+294912*row[1]+18432*row[2]))
	}
}

// Count actual pages by first choosing an excerpt, then its highlighted run.
func literalBP(p map[string]int64) int64 {
	var total int64
	for first := int64(0); first < p["n"]; first++ {
		for last := first; last < p["n"]; last++ {
			for start := first; start <= last; start++ {
				for end := start; end <= last; end++ {
					total += p["header"]
					for page := first; page <= last; page++ {
						if page >= start && page <= end {
							total += p["detail"]
						} else {
							total += p["thumb"]
						}
					}
				}
			}
		}
	}
	return total
}

func TestBPSmallPrograms(t *testing.T) {
	for width := int64(256); width <= 448; width += 16 {
		for _, scale := range []int64{4, 8} {
			for _, header := range []int64{32, 72, 128} {
				for n := int64(0); n <= 9; n++ {
					p := previewBP(n, width, scale, header)
					checkBP(t, p, big.NewInt(literalBP(p)))
				}
			}
		}
	}
}

// Marking one highlighted page gives five weakly ordered endpoints.
// Marking a thumbnail on either side gives one strict inequality, so
// subtracting one from all subsequent endpoints reduces the domain by one.
func markedPagesBP(p map[string]int64) *big.Int {
	n := p["n"]
	headers := new(big.Int).Binomial(n+3, 4)
	detail := new(big.Int).Binomial(n+4, 5)
	side := new(big.Int).Binomial(n+3, 5)
	headers.Mul(headers, big.NewInt(p["header"]))
	detail.Mul(detail, big.NewInt(p["detail"]))
	side.Mul(side, big.NewInt(2*p["thumb"]))
	headers.Add(headers, detail)
	return headers.Add(headers, side)
}

func TestBPWidePrograms(t *testing.T) {
	profiles := [][3]int64{{256, 8, 32}, {448, 4, 128}, {336, 4, 80}, {400, 8, 96}}
	for _, f := range profiles {
		for _, n := range []int64{255, 256, 257, 1024, 1 << 16, 1 << 32, 1 << 39} {
			p := previewBP(n, f[0], f[1], f[2])
			checkBP(t, p, markedPagesBP(p))
		}
		// Sixty consecutive lengths cover all residues modulo 3, 4 and 5.
		const maxN int64 = 1_000_000_000_000
		for n := maxN - 59; n <= maxN; n++ {
			p := previewBP(n, f[0], f[1], f[2])
			checkBP(t, p, markedPagesBP(p))
		}
	}
}

func TestBPFreshResults(t *testing.T) {
	for _, n := range []int64{0, 1, 1_000_000_000_000} {
		p := previewBP(n, 448, 4, 128)
		a, b := Solve(p), Solve(p)
		if a == b {
			t.Fatal("result pointer reused")
		}
		saved := new(big.Int).Set(b)
		a.SetInt64(-1)
		if b.Cmp(saved) != 0 {
			t.Fatal("results share storage")
		}
	}
}
