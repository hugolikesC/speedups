package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

func accepted(t *testing.T, data []byte, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	original := bytes.Clone(data)
	s, m, n, ok := Read(data)
	if !bytes.Equal(data, original) {
		t.Fatal("input was modified")
	}
	if !ok || n != ticks || !slices.Equal(s, state) || len(m) != len(schedule) {
		t.Fatalf("wrong result for valid input of length %d", len(data))
	}
	if cap(s) != len(s) || cap(m) != len(m) {
		t.Fatal("unexpected capacity on top-level output")
	}
	for k, want := range schedule {
		if len(m[k]) != len(want) || cap(m[k]) != len(want) {
			t.Fatalf("matrix %d has the wrong shape", k)
		}
		for j, row := range want {
			if !slices.Equal(m[k][j], row) || cap(m[k][j]) != len(row) {
				t.Fatalf("wrong matrix %d row %d", k, j)
			}
		}
	}
}

func rejected(t *testing.T, data []byte) {
	t.Helper()
	original := bytes.Clone(data)
	s, m, n, ok := Read(data)
	if !bytes.Equal(data, original) {
		t.Fatal("malformed input was modified")
	}
	if ok || s != nil || m != nil || n != 0 {
		t.Fatalf("accepted or partially returned malformed input %.90q", data)
	}
}

func encode(t *testing.T, state []int64, schedule [][][]int64, ticks int64) []byte {
	t.Helper()
	b, err := json.Marshal([3]any{state, schedule, ticks})
	if err != nil {
		t.Fatal(err)
	}
	return b
}

func fixture(d, period, seed int) ([]int64, [][][]int64, int64) {
	// Keep zero-heavy compact rows alongside mixed signed magnitudes.
	index := seed
	value := func() int64 {
		index++
		switch index % 11 {
		case 0, 1, 2, 3:
			return 0
		case 4:
			return 1
		case 5:
			return -1
		case 6:
			return 1_000_000
		case 7:
			return -1_000_000
		case 8:
			return int64(index % 10)
		default:
			return int64(index)*57839%2_000_001 - 1_000_000
		}
	}
	state := make([]int64, d)
	for i := range state {
		state[i] = value()
	}
	schedule := make([][][]int64, period)
	for k := range schedule {
		schedule[k] = make([][]int64, d)
		for j := range schedule[k] {
			row := make([]int64, d+1)
			for i := range row {
				row[i] = value()
			}
			schedule[k][j] = row
		}
	}
	ticks := []int64{0, 1, 1_000_000_000_000_000, 999_999_999_999_999, int64(seed) * 918273}
	return state, schedule, ticks[seed%len(ticks)]
}

// Add only legal padding around punctuation and signs to whole zero tokens.
func decorate(raw []byte, seed int) []byte {
	if seed%4 == 0 {
		return raw
	}
	gaps := []string{"", " ", "\t", "\r\n", "\n \r\t "}
	out := make([]byte, 0, len(raw)*3)
	for i, c := range raw {
		if seed%4 != 1 && (c == '[' || c == ']' || c == ',') {
			out = append(out, gaps[(i+seed)%len(gaps)]...)
			out = append(out, c)
			out = append(out, gaps[(3*i+seed)%len(gaps)]...)
			continue
		}
		if seed%2 == 1 && c == '0' && i > 0 && (raw[i-1] == '[' || raw[i-1] == ',') {
			out = append(out, '-')
		}
		out = append(out, c)
	}
	return out
}

func TestGeneratedSchedules(t *testing.T) {
	for k := 0; k < 640; k++ {
		state, schedule, ticks := fixture(1+k%7, 1+(k/7)%5, k)
		raw := encode(t, state, schedule, ticks)
		accepted(t, decorate(raw, k), state, schedule, ticks)
	}
}

func TestShortAndMixed(t *testing.T) {
	accepted(t, []byte("[[0],[[[0,0]]],0]"), []int64{0}, [][][]int64{{{0, 0}}}, 0)
	accepted(t, []byte("[[0],[[[1,2]],[[3,4]]],0]"), []int64{0}, [][][]int64{{{1, 2}}, {{3, 4}}}, 0)
	accepted(t, []byte("[[3,1],[[[1,0,1],[0,1,-2]]],1000]"),
		[]int64{3, 1}, [][][]int64{{{1, 0, 1}, {0, 1, -2}}}, 1000)
	accepted(t, []byte(" \r[\t[-0 ] , [ [ [ -0 ,\n -0 ] ] ],-0 ]\n"),
		[]int64{0}, [][][]int64{{{0, 0}}}, 0)
	accepted(t, []byte("[[-1000000],[[[9,-1000000]],[[1000000, 0]]],1000000000000000]"),
		[]int64{-1000000}, [][][]int64{{{9, -1000000}}, {{1000000, 0}}}, 1_000_000_000_000_000)
}

func TestMalformedStructure(t *testing.T) {
	bad := []string{
		"", " ", "null", "[]", "{}", "[[0],[[[0,0]]]]", "[[0],[[[0,0]]],0,1]",
		"[[],[[[0,0]]],0]", "[[0],[],0]", "[[0],[[]],0]", "[[0],[[[]]],0]",
		"[[0],[[[0]]],0]", "[[0],[[[0,0,0]]],0]", "[[0],[[[0,0],[1,1]]],0]",
		"[[1,2],[[[1,0,4]]],0]", "[[1,2],[[[1,0,4],[0,1]]],0]",
		"[[0],[[0,0]],0]", "[[[0]],[[[0,0]]],0]", "[[0],[[[[0,0]]]],0]",
		"[0,[[[0,0]]],0]", "[[0],[[[0,0]]],[0]]", "[[0],[[[0,[0]]]],0]",
		"[[0,],[[[0,0]]],0]", "[[,0],[[[0,0]]],0]", "[[0] [[[0,0]]],0]",
		"[[0],[[[0,0]]] 0]", "[[0],[[[0,0]],],0]", "[[0],[[[0,0],]],0]",
		"[[0],[[[0,0,]]],0]", "[[0],[[[0,0]]],0,]", "[[0],[[[0 0]]],0]",
		"[[0],[[[0,,0]]],0]", "[[0],[[[0,0]][[1,1]]],0]",
		"[[0],[[[0,0]],[[1,1]],,[[2,2]]],0]", "[[0],[[[0,0]]],]",
		"[[0],null,0]", "[[0],[null],0]", "[[0],[[null]],0]",
		"[[0],[[[0,0]]],0]x", "[[0],[[[0,0]]],0]]", "[[0],[[[0,0]]],0] []",
		"\ufeff[[0],[[[0,0]]],0]", "\u00a0[[0],[[[0,0]]],0]",
		"[[0],/*comment*/[[[0,0]]],0]", "[[0],[[[0,0]]],0]//comment",
		"[[0],[[[0,0]]],-1]", "[[0],[[[0,0]]],1000000000000001]",
		"[[1000001],[[[0,0]]],0]", "[[-1000001],[[[0,0]]],0]",
		"[[0],[[[1000001,0]]],0]", "[[0],[[[0,-1000001]]],0]",
	}
	for _, raw := range bad {
		rejected(t, []byte(raw))
	}
}

func TestMalformedNumbers(t *testing.T) {
	bad := []string{
		"", "-", "+0", "+1", "--2", "- 1", "-\t0", "-\n1", "1 2", "0 0",
		"00", "01", "-00", "-01", ".0", "1.", "-1.0", "1e3", "1E+0",
		"0x8", "1_0", "null", "true", "\"1\"", "NaN", "\u0661", "\x00",
		"9223372036854775808", "-9223372036854775809", "18446744073709551616",
		strings.Repeat("9", 100000), "-" + strings.Repeat("0", 100000),
	}
	for _, value := range bad {
		rejected(t, []byte("[["+value+"],[[[0,0]]],0]"))
		rejected(t, []byte("[[0],[[["+value+",0]]],0]"))
		rejected(t, []byte("[[0],[[[0,"+value+"]]],0]"))
		rejected(t, []byte("[[0],[[[0,0]]],"+value+"]"))
	}
}

func TestEveryTruncation(t *testing.T) {
	s, m, n := fixture(3, 3, 2)
	full := encode(t, s, m, n)
	for i := 0; i < len(full); i++ {
		rejected(t, full[:i])
	}
	accepted(t, full, s, m, n)
}

func TestPaddingAlphabet(t *testing.T) {
	for b := 0; b < 256; b++ {
		infix := append([]byte("[[0],"), byte(b))
		infix = append(infix, "[[[0,0]]],0]"...)
		field := append([]byte("[[0],[[[0"), byte(b))
		field = append(field, ",0]]],0]"...)
		suffix := append([]byte("[[0],[[[0,0]]],0]"), byte(b))
		for _, data := range [][]byte{infix, field, suffix} {
			switch byte(b) {
			case ' ', '\t', '\n', '\r':
				accepted(t, data, []int64{0}, [][][]int64{{{0, 0}}}, 0)
			default:
				rejected(t, data)
			}
		}
	}
}

func TestDimensionsAndMaximumBatch(t *testing.T) {
	for _, d := range []int{0, 1, 2, 15, 16, 17} {
		for _, period := range []int{0, 1, 2, 15, 16, 17} {
			s, m, n := fixture(d, period, 7)
			b := encode(t, s, m, n)
			if d < 1 || d > 16 || period < 1 || period > 16 {
				rejected(t, b)
			} else {
				accepted(t, b, s, m, n)
			}
		}
	}
	for _, width := range []int{16, 18} {
		s, m, n := fixture(16, 16, 12)
		m[15][15] = make([]int64, width)
		rejected(t, encode(t, s, m, n))
	}
	s, m, n := fixture(16, 16, 2)
	m[15] = m[15][:15]
	m[0] = append(m[0], make([]int64, 17))
	// An extra row and a missing row preserve the opening bracket count.
	rejected(t, encode(t, s, m, n))
}

func TestInputLimit(t *testing.T) {
	const limit = 128 << 10
	const head = "[[0],[[[0,"
	const tail = "0]]],0]"
	data := bytes.Repeat([]byte{' '}, limit+1)
	copy(data, head)
	copy(data[limit-1-len(tail):], tail)
	for _, size := range []int{limit - 1, limit} {
		accepted(t, data[:size], []int64{0}, [][][]int64{{{0, 0}}}, 0)
	}
	rejected(t, data)
	rejected(t, bytes.Repeat([]byte{'['}, limit))
	rejected(t, append([]byte("[[0],["), bytes.Repeat([]byte{'['}, limit-6)...))
}

func TestIndependentResults(t *testing.T) {
	data := []byte("[[1,2],[[[3,4,5],[6,7,8]],[[9,0,1],[2,3,4]]],8]")
	original := bytes.Clone(data)
	s, m, _, ok := Read(data)
	x, y, _, again := Read(data)
	if !ok || !again {
		t.Fatal("valid repeated input rejected")
	}
	s[0], m[0][0][0] = 42, 43
	if x[0] != 1 || y[0][0][0] != 3 || m[0][1][0] != 6 || m[1][0][0] != 9 || !bytes.Equal(data, original) {
		t.Fatal("results alias another read, another row or the input")
	}
}
