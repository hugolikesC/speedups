// Package parser reads a bounded integer state, matrix schedule and tick count.
package parser

import "bytes"

const (
	maxBytes     = 128 << 10
	maxDimension = 16
	maxSteps     = 16
	maxEntry     = 1_000_000
	maxTicks     = 1_000_000_000_000_000
)

func space(b []byte) []byte {
	for len(b) != 0 {
		switch b[0] {
		case ' ', '\n', '\r', '\t':
			b = b[1:]
		default:
			return b
		}
	}
	return b
}

// take returns nil on mismatch. Every use is followed by a mandatory
// nonempty token, so an empty suffix never hides a missing delimiter.
func take(b []byte, token byte) []byte {
	if len(b) != 0 && b[0] == token {
		return b[1:]
	}
	b = space(b)
	if len(b) == 0 || b[0] != token {
		return nil
	}
	return b[1:]
}

// Every number must have a following delimiter. Skip whitespace before
// the sign but never between the sign and the first digit.
func decimal(b []byte, bound int64) (int64, []byte) {
	b = space(b)
	if len(b) < 2 {
		return 0, nil
	}
	negative := b[0] == '-'
	if negative {
		b = b[1:]
		if len(b) < 2 {
			return 0, nil
		}
	}
	first := b[0] - '0'
	if first > 9 || (first == 0 && b[1]-'0' <= 9) {
		return 0, nil
	}
	value := int64(first)
	for i := 1; i < len(b); i++ {
		d := b[i] - '0'
		if d > 9 {
			if negative {
				value = -value
			}
			return value, b[i:]
		}
		// The previous prefix was at most 10^15. The next multiply
		// and addition therefore fit before we check the new prefix.
		value = value*10 + int64(d)
		if value > bound {
			return 0, nil
		}
	}
	return 0, nil
}

// vector reads a nonempty array and returns its suffix and length.
// Zero length denotes failure, including an excess element.
func vector(b []byte, dst []int64) ([]byte, int) {
	b = take(b, '[')
	for i := range dst {
		if len(b) < 2 {
			return nil, 0
		}
		// Small compact coefficients have both digit and separator
		// available under the same bounds check.
		d, sep := b[0]-'0', b[1]
		if d <= 9 && (sep == ',' || sep == ']') {
			dst[i] = int64(d)
			b = b[2:]
		} else {
			v, rest := decimal(b, maxEntry)
			rest = space(rest)
			if len(rest) == 0 {
				return nil, 0
			}
			sep = rest[0]
			if sep != ',' && sep != ']' {
				return nil, 0
			}
			dst[i] = v
			b = rest[1:]
		}
		if sep == ']' {
			return b, i + 1
		}
	}
	return nil, 0
}

// A scalar state and one step need exactly three values. Two rows
// imply d <= 2 and at most 2 + 2*3 values.
type scalarJob struct {
	values   [3]int64
	rows     [1][]int64
	matrices [1][][]int64
}

type shortJob struct {
	values   [8]int64
	rows     [2][]int64
	matrices [2][][]int64
}

// Read validates the whole document, returning no partial data on failure.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	if len(data) < 17 || len(data) > maxBytes {
		return nil, nil, 0, false
	}
	var stateBuffer [maxDimension]int64
	b, d := vector(take(data, '['), stateBuffer[:])
	if d == 0 {
		return nil, nil, 0, false
	}
	b = take(take(b, ','), '[')
	width := d + 1
	// Each matrix, including its following comma or schedule close,
	// takes at least 2*(d+1)^2 bytes. The shortest remaining tail is ,0].
	minimum := 2 * width * width
	if len(b) < minimum+3 {
		return nil, nil, 0, false
	}
	steps := 1
	if len(b) >= 2*minimum+3 {
		// One matrix opener and d row openers per step. The count only
		// sizes bounded storage. The parser still consumes every token.
		opens := bytes.Count(b, []byte{'['})
		if opens < width || opens > maxSteps*width || opens%width != 0 {
			return nil, nil, 0, false
		}
		steps = opens / width
		if len(b) < steps*minimum+3 {
			return nil, nil, 0, false
		}
	}
	rowCount := d * steps
	var values []int64
	var rows [][]int64
	var schedule [][][]int64
	switch rowCount {
	case 1:
		small := new(scalarJob)
		values = small.values[:]
		rows = small.rows[:]
		schedule = small.matrices[:]
	case 2:
		small := new(shortJob)
		values = small.values[:]
		rows = small.rows[:]
		schedule = small.matrices[:steps:steps]
	default:
		values = make([]int64, d+rowCount*width)
		rows = make([][]int64, rowCount)
		schedule = make([][][]int64, steps)
	}
	state := values[:d:d]
	copy(state, stateBuffer[:d])
	values = values[d:]
	for k := range schedule {
		if k != 0 {
			b = take(b, ',')
		}
		b = take(b, '[')
		matrix := rows[:d:d]
		rows = rows[d:]
		for i := range matrix {
			if i != 0 {
				b = take(b, ',')
			}
			row := values[:width:width]
			values = values[width:]
			var count int
			b, count = vector(b, row)
			if count != width {
				return nil, nil, 0, false
			}
			matrix[i] = row
		}
		b = take(b, ']')
		schedule[k] = matrix
	}
	b = take(take(b, ']'), ',')
	ticks, tail := decimal(b, maxTicks)
	tail = space(tail)
	if ticks < 0 || len(tail) == 0 || tail[0] != ']' || len(space(tail[1:])) != 0 {
		return nil, nil, 0, false
	}
	return state, schedule, ticks, true
}
