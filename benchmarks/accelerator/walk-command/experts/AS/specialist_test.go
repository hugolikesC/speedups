package expert

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// Fit each line from scratch, including repeated traversals of a short bulletin.
func fitLines(widths []int, measure int) ([]int, []int64) {
	next, cost := make([]int, len(widths)), make([]int64, len(widths))
	for start := range widths {
		at, used, words := start, 0, 0
		for {
			more := widths[at]
			if words != 0 {
				more += 3
			}
			if used+more > measure {
				break
			}
			used += more
			words++
			at = (at + 1) % len(widths)
		}
		next[start] = at
		cost[start] = int64(measure - used - 3*(words-1))
	}
	return next, cost
}

type lineAnswer struct {
	word  int
	total *big.Int
}

func checkLines(t *testing.T, next []int, cost []int64, queries [][2]int64, want []lineAnswer) {
	t.Helper()
	savedNext, savedCost, savedQueries := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	words, sums := Solve(next, cost, queries)
	if !slices.Equal(next, savedNext) || !slices.Equal(cost, savedCost) || !slices.Equal(queries, savedQueries) {
		t.Fatal("input changed")
	}
	if len(words) != len(queries) || len(sums) != len(queries) || len(want) != len(queries) {
		t.Fatal("wrong answer count")
	}
	seen := make(map[*big.Int]bool, len(sums))
	for i, w := range want {
		if words[i] != w.word || sums[i] == nil || sums[i].Cmp(w.total) != 0 {
			t.Fatalf("size %d query %d %v got (%d,%v), want (%d,%v)", len(next), i, queries[i], words[i], sums[i], w.word, w.total)
		}
		if seen[sums[i]] {
			t.Fatalf("shared integer at query %d", i)
		}
		seen[sums[i]] = true
	}
}

func compareLiteral(t *testing.T, widths []int, measure int, queries [][2]int64) {
	t.Helper()
	next, cost := fitLines(widths, measure)
	want := make([]lineAnswer, len(queries))
	for i, q := range queries {
		x, sum := int(q[0]), int64(0)
		for lines := q[1]; lines > 0; lines-- {
			sum += cost[x]
			x = next[x]
		}
		want[i] = lineAnswer{x, big.NewInt(sum)}
	}
	checkLines(t, next, cost, queries, want)
}

func TestBulletinStarts(t *testing.T) {
	compareLiteral(t, []int{9}, 240, nil)
	rng := rand.New(rand.NewSource(7519))
	lengths := []int{1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13}
	for _, n := range []int{1, 2, 3, 5, 7, 10, 19, 38, 71, 127, 257} {
		for measure := 240; measure <= 320; measure += 8 {
			widths := make([]int, n)
			for start := 0; start < n; {
				end := min(n, start+5+rng.Intn(13))
				pitch := 6 + rng.Intn(3)
				for i := start; i < end; i++ {
					widths[i] = pitch*lengths[rng.Intn(len(lengths))] + rng.Intn(5) - 2
				}
				widths[end-1] += 3
				start = end
			}
			var queries [][2]int64
			for _, x := range rng.Perm(n) {
				for _, lines := range []int{n + 1, 0, 7, n - 1, 1, 2*n + 5, 2, n, 3, 7} {
					queries = append(queries, [2]int64{int64(x), int64(lines)})
				}
			}
			compareLiteral(t, widths, measure, queries)
		}
	}
}

func TestCrossingPredecessorRun(t *testing.T) {
	// Starts 5 and 0 both reach 4. Word 5 enters a five-line cycle,
	// replacing the initial +6 departure of word 0 with a -9 departure.
	next, cost := fitLines([]int{54, 54, 54, 54, 54, 9}, 240)
	const horizon = 1_000_000_000_000_000
	const base = -30 * (horizon / 5)
	queries := [][2]int64{{5, horizon}, {0, horizon - 1}, {4, horizon - 1}, {2, horizon}, {5, horizon}, {0, 0}, {5, 1}}
	want := []lineAnswer{
		{0, big.NewInt(base - 15)}, {1, big.NewInt(base + 9)}, {0, big.NewInt(base - 6)},
		{2, big.NewInt(base)}, {0, big.NewInt(base - 15)}, {0, big.NewInt(0)}, {4, big.NewInt(-9)},
	}
	checkLines(t, next, cost, queries, want)
}

func TestLongApproachToCycle(t *testing.T) {
	// Only the line at zero fits a fifth word. With 4m+1 words, the
	// first 3m+1 departures from start 4 land exactly on cycle word 5.
	const m = 4096
	const depth = 3*m + 1
	widths := make([]int, 4*m+1)
	for i := range widths {
		widths[i] = 57
	}
	widths[0], widths[4] = 27, 27
	bound := int64(len(widths) / 46)
	compareLiteral(t, widths, 240, [][2]int64{{4, bound}, {1, 11}, {3, bound - 1}})
	compareLiteral(t, widths, 240, [][2]int64{
		{4, depth}, {4, depth - 1}, {4, depth + 1}, {4, depth + m}, {5, m}, {0, 2*m + 1}, {4, 3}, {1, 7},
		{4, bound}, {4, bound + 1},
	})
}

func TestUniformLineLengths(t *testing.T) {
	const horizon = 1_000_000_000_000_000
	for _, layout := range []struct{ n, width, measure, advance, adjustment int }{
		{1, 23, 240, 9, -15}, {2, 23, 240, 9, -15}, {18, 23, 240, 9, -15},
		{20, 23, 240, 9, -15}, {20, 53, 264, 4, 34},
	} {
		widths := make([]int, layout.n)
		for i := range widths {
			widths[i] = layout.width
		}
		next, cost := fitLines(widths, layout.measure)
		for _, adjustment := range []int64{int64(layout.adjustment), 1_000_000, -1_000_000} {
			// The two extreme costs stress exact arithmetic on the same line graph.
			for i := range cost {
				cost[i] = adjustment
			}
			var queries [][2]int64
			var want []lineAnswer
			for x := int64(layout.n) - 1; x >= 0; x-- {
				for _, lines := range []int64{horizon, 0, horizon - 1, 2, 1, 3, horizon} {
					queries = append(queries, [2]int64{x, lines})
					end := int((x + lines*int64(layout.advance)) % int64(layout.n))
					total := new(big.Int).Mul(big.NewInt(lines), big.NewInt(adjustment))
					want = append(want, lineAnswer{end, total})
				}
			}
			checkLines(t, next, cost, queries, want)
		}
	}
}

func TestCancellingLineCosts(t *testing.T) {
	// Nine words per line on a twenty-word bulletin always flips parity.
	// Use synthetic costs on that graph to straddle the product bound.
	widths := make([]int, 20)
	for i := range widths {
		widths[i] = 23
	}
	next, cost := fitLines(widths, 240)
	const horizon = 1_000_000_000_000_000
	queries := [][2]int64{{17, horizon}, {5, horizon - 1}, {4, horizon - 1}, {9, 3}, {4, 21}}
	for _, pair := range []int64{0, 270, -270, 271, -271} {
		even := int64(1_000_000)
		if pair < 0 {
			even = -even
		}
		for i := 0; i < len(cost); i += 2 {
			cost[i], cost[i+1] = even, pair-even
		}
		want := make([]lineAnswer, len(queries))
		for i, q := range queries {
			total := q[1]/2*pair + (q[1]%2)*cost[q[0]]
			want[i] = lineAnswer{int((q[0] + 9*q[1]) % 20), big.NewInt(total)}
		}
		checkLines(t, next, cost, queries, want)
	}
}

func TestIndependentLineTotals(t *testing.T) {
	next, cost := fitLines([]int{54, 54, 54, 54, 54, 9}, 240)
	qs := [][2]int64{{0, 5}, {0, 5}, {0, 0}, {0, 0}}
	_, first := Solve(next, cost, qs)
	_, second := Solve(next, cost, qs)
	first[0].SetInt64(123)
	first[2].SetInt64(456)
	if first[1].Cmp(big.NewInt(-30)) != 0 || first[3].Sign() != 0 ||
		second[0].Cmp(big.NewInt(-30)) != 0 || second[2].Sign() != 0 {
		t.Fatal("editing a returned total affected another result")
	}
}
