// Package expert computes movement forecasts for contiguous label batches.
package expert

import (
	"math/big"
	"math/bits"
)

const (
	// A printer has at most 60 phases plus an absorbed tail of eight.
	maxPrinter  = 68
	maxBatch    = 66
	maxMovement = 1_000_000
	// Reserve space for the difference of two signed suffix sums.
	budget    = (1<<63 - 1) - 2*maxPrinter*maxMovement
	safeLap   = budget / 1_000_000_000_000_000
	safeTurns = budget / (maxBatch * maxMovement)
)

// One cell per query. The optional single-word backing store belongs only
// to this cell, including when two queries have identical answers.
type totalCell struct {
	value big.Int
	word  [1]big.Word
}

func (cell *totalCell) finish(part, lap, turns int64) *big.Int {
	if turns <= safeTurns || (lap >= -safeLap && lap <= safeLap) {
		v := part + lap*turns
		if bits.UintSize == 32 || v == 0 {
			return cell.value.SetInt64(v)
		}
		if v < 0 {
			cell.word[0] = big.Word(-v)
			cell.value.SetBits(cell.word[:])
			return cell.value.Neg(&cell.value)
		}
		cell.word[0] = big.Word(v)
		return cell.value.SetBits(cell.word[:])
	}
	var operand big.Int
	total := cell.value.SetInt64(turns)
	total.Mul(total, operand.SetInt64(lap))
	return total.Add(total, operand.SetInt64(part))
}

// suffix includes the current departure through the end of the batch.
// Setup phases extend that sum backwards by one or two departures.
type phase struct {
	suffix   int32
	back     uint8
	position int8
	width    uint8
}

func indexPrinters(next []int, cost []int64) []phase {
	table := make([]phase, len(next))
	first := 0
	for last, target := range next {
		if target == last+1 {
			continue
		}
		if target == first {
			// A contiguous batch, including a possible single-phase cycle.
			width := uint8(last + 1 - first)
			var suffix int32
			for p := last; p >= first; p-- {
				suffix += int32(cost[p])
				table[p] = phase{suffix, uint8(p - first), int8(p - first), width}
			}
		} else {
			// Alignment points to the first batch phase. Every other
			// setup action points to the already indexed alignment.
			to := table[target]
			table[last] = phase{
				to.suffix + int32(cost[last]),
				to.back + uint8(last-target),
				to.position - 1,
				to.width,
			}
		}
		first = last + 1
	}
	return table
}

// A sparse request visits at most two setup states and one batch.
// The same workspace serves every request in this call.
type shortWalk struct {
	path [maxBatch]int
	paid [maxBatch + 1]int64
}

func (w *shortWalk) read(next []int, cost []int64, start int, ticks int64) (int, int64, int64, int64) {
	var setup int64
	// A backwards edge without a consecutive predecessor is a setup
	// action. The strict comparison also implies start > 0.
	for ticks > 0 && next[start] < start && next[start-1] != start {
		setup += cost[start]
		start = next[start]
		ticks--
	}
	if ticks == 0 {
		return start, setup, 0, 0
	}
	p := start
	for i := range w.path {
		w.path[i] = p
		w.paid[i+1] = w.paid[i] + cost[p]
		p = next[p]
		length := int64(i + 1)
		if length == ticks {
			return p, setup + w.paid[i+1], 0, 0
		}
		if p == start {
			r := ticks % length
			return w.path[r], setup + w.paid[r], w.paid[i+1], ticks / length
		}
	}
	panic("invalid printer batch")
}

// Solve returns the next phase and net movement for each request in order.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	cells := make([]totalCell, len(queries))
	var walk shortWalk
	var table []phase
	dense := len(queries) > 2 && len(queries)*maxPrinter > len(next)
	for i, q := range queries {
		start, ticks := int(q[0]), q[1]
		var part, lap, turns int64
		switch {
		case ticks == 0:
			states[i] = start
		case ticks == 1:
			states[i], part = next[start], cost[start]
		case !dense:
			states[i], part, lap, turns = walk.read(next, cost, start, ticks)
		default:
			if table == nil {
				table = indexPrinters(next, cost)
			}
			from := table[start]
			base := start - int(from.back)
			// Two steps always suffice to leave setup.
			position := ticks + int64(from.position)
			width := int64(from.width)
			turns = position / width
			end := base + int(position%width)
			states[i] = end
			part = int64(from.suffix) - int64(table[end].suffix)
			lap = int64(table[base].suffix)
		}
		totals[i] = cells[i].finish(part, lap, turns)
	}
	return states, totals
}
