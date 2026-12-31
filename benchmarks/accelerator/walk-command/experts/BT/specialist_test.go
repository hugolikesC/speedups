package expert

import (
	"math/big"
	"slices"
	"testing"
)

const maxTicks int64 = 1_000_000_000_000_000

type sheet struct {
	next []int
	cost []int64
}

// Append an explicit list of motions with one handoff after its final tick.
func (s *sheet) run(dest int, moves ...int64) {
	for _, move := range moves {
		s.next = append(s.next, len(s.next)+1)
		s.cost = append(s.cost, move)
	}
	s.next[len(s.next)-1] = dest
}

func clips() sheet {
	var s sheet
	s.run(0, 0)
	s.run(0, 6, 3, 0)

	idle := len(s.next)
	s.run(idle, -3, -3, -3, 3, 3, 3)
	s.run(idle, -9, -6, -3, 0)
	s.run(idle+3, -12, -6, 0)

	right := len(s.next)
	s.run(right, 15, 15, 15, 15, 7, 7, 7, 7)
	s.run(right, 2, 4, 6, 8, 11)
	s.run(right+4, 17, 14, 11)
	s.run(right, 26, 21, 16, 11)

	left := len(s.next)
	s.run(left, -21, -21, -21, -21, -21, -21, -21, -21, -19, -19, -19, -19, -19, -19, -19, -19)
	s.run(left, -1, -3, -5, -6, -8, -10, -11, -13, -15, -16, -18, -20)
	s.run(left+8, -42, -40, -38, -36, -34, -32, -30, -28, -26, -24, -22, -20)
	return s
}

func finalLoop(s *sheet, length int, direction int64) {
	moves := make([]int64, length)
	moves[length/2] = 7 * direction
	for j := 0; j < length/2; j++ {
		moves[j] = 10 * direction
		moves[length-1-j] = 4 * direction
	}
	s.run(len(s.next), moves...)
}

// Use a literal loop for short requests. For long requests twelve ticks
// guarantee cycle membership. Trace one lap from that actual phase.
func reference(s sheet, frame int, ticks int64) (int, int64) {
	var total int64
	if ticks > 64 {
		for i := 0; i < 12; i++ {
			total += s.cost[frame]
			frame = s.next[frame]
		}
		ticks -= 12
		origin := frame
		var length, delta int64
		for {
			delta += s.cost[frame]
			frame = s.next[frame]
			length++
			if frame == origin {
				break
			}
		}
		total += (ticks / length) * delta
		ticks %= length
	}
	for ; ticks > 0; ticks-- {
		total += s.cost[frame]
		frame = s.next[frame]
	}
	return frame, total
}

func verify(t *testing.T, s sheet, requests [][2]int64) {
	t.Helper()
	beforeNext, beforeCost, beforeQueries := slices.Clone(s.next), slices.Clone(s.cost), slices.Clone(requests)
	frames, amounts := Solve(s.next, s.cost, requests)
	if !slices.Equal(beforeNext, s.next) || !slices.Equal(beforeCost, s.cost) || !slices.Equal(beforeQueries, requests) {
		t.Fatal("input changed")
	}
	if len(frames) != len(requests) || len(amounts) != len(requests) {
		t.Fatalf("length mismatch for %d requests", len(requests))
	}
	seen := map[*big.Int]bool{}
	for i, q := range requests {
		if amounts[i] == nil || seen[amounts[i]] {
			t.Fatalf("missing or reused displacement at %d", i)
		}
		seen[amounts[i]] = true
		state, delta := reference(s, int(q[0]), q[1])
		if frames[i] != state || amounts[i].Cmp(big.NewInt(delta)) != 0 {
			t.Fatalf("request %d %v got (%d,%v), want (%d,%d)", i, q, frames[i], amounts[i], state, delta)
		}
	}
	if len(requests) > 1 {
		amounts[0].SetInt64(-713)
		amounts[0].Lsh(amounts[0], 130)
		for i := 1; i < len(requests); i++ {
			_, delta := reference(s, int(requests[i][0]), requests[i][1])
			if amounts[i].Cmp(big.NewInt(delta)) != 0 {
				t.Fatalf("mutating first displacement affected result %d", i)
			}
		}
	}
}

func TestClipPositions(t *testing.T) {
	s := clips()
	verify(t, s, nil)
	var batch [][2]int64
	for x := len(s.next) - 1; x >= 0; x-- {
		for ticks := int64(0); ticks <= 36; ticks++ {
			q := [2]int64{int64(x), ticks}
			batch = append(batch, q)
			verify(t, s, [][2]int64{q})
		}
		for _, ticks := range []int64{64, 65, 1 << 31, maxTicks - 1, maxTicks} {
			q := [2]int64{int64(x), ticks}
			batch = append(batch, q)
			verify(t, s, [][2]int64{q, q})
		}
	}
	batch = append(batch, batch[0], batch[17], batch[0])
	verify(t, s, batch)
}

func TestTruncatedCycles(t *testing.T) {
	for period := 1; period <= 16; period++ {
		for _, direction := range []int64{-1, 1} {
			var alone sheet
			finalLoop(&alone, period, direction)
			padded := clips()
			offset := int64(len(padded.next))
			finalLoop(&padded, period, direction)
			var dense [][2]int64
			for i := int64(0); i < int64(period); i++ {
				for _, steps := range []int64{0, 1, 2, int64(period) - 1, int64(period), int64(period) + 1, maxTicks - 3, maxTicks} {
					dense = append(dense, [2]int64{i, steps})
					verify(t, padded, [][2]int64{{i + offset, steps}})
				}
			}
			verify(t, alone, dense)
		}
	}
}

func TestTruncatedApproach(t *testing.T) {
	for _, moves := range [][]int64{{8}, {4, 8}} {
		s := clips()
		base := len(s.next)
		s.run(base, 10, 10, 10, 10, 10, 10, 6, 6, 6, 6, 6, 6)
		start := int64(len(s.next))
		s.run(base, moves...)
		batch := [][2]int64{{start, 1}, {start, 2}, {start, 9}, {start, maxTicks}, {start, 0}, {start, 2}}
		verify(t, s, batch)
		verify(t, s, batch[3:4])
	}
}
