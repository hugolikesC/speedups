package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

func validInput(t *testing.T, data []byte, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	before := bytes.Clone(data)
	got, steps, count, ok := Read(data)
	if !bytes.Equal(data, before) {
		t.Fatal("valid input mutated")
	}
	if !ok || count != ticks || !slices.Equal(got, state) || len(steps) != len(schedule) {
		t.Fatalf("bad result for %d bytes, dimension %d, period %d, ticks %d", len(data), len(state), len(schedule), ticks)
	}
	if cap(got) != len(got) {
		t.Fatal("state has spare capacity into the matrices")
	}
	for i, matrix := range schedule {
		if len(steps[i]) != len(matrix) || cap(steps[i]) != len(matrix) {
			t.Fatalf("matrix %d has the wrong dimensions", i)
		}
		for j, row := range matrix {
			if !slices.Equal(steps[i][j], row) || cap(steps[i][j]) != len(row) {
				t.Fatalf("incorrect row %d of matrix %d", j, i)
			}
		}
	}
}

func invalidInput(t *testing.T, data []byte) {
	t.Helper()
	before := bytes.Clone(data)
	state, schedule, ticks, ok := Read(data)
	if ok || state != nil || schedule != nil || ticks != 0 {
		t.Fatalf("accepted or partially returned malformed input of length %d beginning %q", len(data), data[:min(len(data), 65)])
	}
	if !bytes.Equal(before, data) {
		t.Fatal("invalid input mutated")
	}
}

func sample(d, period int, seed uint64) ([]int64, [][][]int64) {
	entry := func() int64 {
		seed = seed*6364136223846793005 + 1442695040888963407
		switch seed >> 60 {
		case 0:
			return -1_000_000
		case 1:
			return 1_000_000
		case 2, 3, 4:
			return 0
		case 5, 6:
			return 1
		case 7:
			return -1
		case 8:
			return 9
		default:
			return int64(seed%2_000_001) - 1_000_000
		}
	}
	state := make([]int64, d)
	for j := range state {
		state[j] = entry()
	}
	steps := make([][][]int64, period)
	for i := range steps {
		matrix := make([][]int64, d)
		for j := range matrix {
			row := make([]int64, d+1)
			for k := range row {
				row[k] = entry()
			}
			matrix[j] = row
		}
		steps[i] = matrix
	}
	return state, steps
}

func serialize(t *testing.T, state []int64, schedule [][][]int64, ticks int64) []byte {
	t.Helper()
	raw, err := json.Marshal([]any{state, schedule, ticks})
	if err != nil {
		t.Fatal(err)
	}
	return raw
}

func withSpaces(input []byte) []byte {
	out := []byte("\t \r\n")
	for _, c := range input {
		switch c {
		case '[', ']', ',':
			out = append(out, ' ', '\r', c, '\t', '\n')
		default:
			out = append(out, c)
		}
	}
	return out
}

func TestGenerated(t *testing.T) {
	for i := 0; i < 672; i++ {
		state, schedule := sample(1+i%6, 1+i/6%5, uint64(i+1))
		ticks := int64(i) * 1_000_000_007
		if i%9 == 0 {
			ticks = 1_000_000_000_000_000
		}
		data := serialize(t, state, schedule, ticks)
		if i%3 == 1 {
			data = withSpaces(data)
		}
		validInput(t, data, state, schedule, ticks)
	}
}

func TestExtremes(t *testing.T) {
	validInput(t, []byte("[[0],[[[0,0]]],0]"), []int64{0}, [][][]int64{{{0, 0}}}, 0)
	validInput(t, []byte(" \t[[ -0 ], \r[[[ -0 , 1000000 ]]], -0 ]\n"), []int64{0}, [][][]int64{{{0, 1000000}}}, 0)
	validInput(t, []byte("[[-1000000,1000000],[[[1000000,-1000000,9],[0,-0,-1]]],1000000000000000]"),
		[]int64{-1_000_000, 1_000_000}, [][][]int64{{{1_000_000, -1_000_000, 9}, {0, 0, -1}}}, 1_000_000_000_000_000)
	for _, size := range [][2]int{{1, 16}, {16, 1}, {15, 15}, {16, 16}} {
		state, schedule := sample(size[0], size[1], 127)
		raw := serialize(t, state, schedule, 0)
		validInput(t, raw, state, schedule, 0)
		padded := append(bytes.Repeat([]byte{' '}, 131072-len(raw)), raw...)
		validInput(t, padded, state, schedule, 0)
		invalidInput(t, append(padded, '\n'))
	}
	for _, size := range [][2]int{{0, 1}, {1, 0}, {17, 1}, {1, 17}, {16, 17}, {17, 16}} {
		state, schedule := sample(size[0], size[1], 99)
		invalidInput(t, serialize(t, state, schedule, 3))
	}
}

func TestMalformedNumbers(t *testing.T) {
	for _, value := range []string{
		"", " ", "-", "+0", "+1", "--1", "-+1", "- 0", "-\t1", "-\n2",
		"00", "-00", "01", "-01", "0000000", "9 9", "0e0", "1E3", "1e+1", "-1e-2",
		"0.0", "1.", ".9", "-.5", "1_000", "0x10", "null", "true", "false", "\"0\"",
		"[]", "{}", "[2]", "NaN", "Infinity", "０", "\x00", "1\x00", "5\v", "\f7",
		"9223372036854775808", "18446744073709551616", "-18446744073709551616",
		strings.Repeat("9", 120000), "-" + strings.Repeat("0", 120000),
	} {
		invalidInput(t, []byte("[["+value+"],[[[1,0]]],1]"))
		invalidInput(t, []byte("[[1],[[["+value+",0]]],1]"))
		invalidInput(t, []byte("[[1],[[[1,"+value+"]]],1]"))
		invalidInput(t, []byte("[[1],[[[1,0]]],"+value+"]"))
	}
	for _, v := range []string{"1000001", "-1000001", "10000000", "-9999999"} {
		invalidInput(t, []byte("[["+v+"],[[[1,1]]],0]"))
		invalidInput(t, []byte("[[1],[[[1,"+v+"]]],0]"))
	}
	for _, v := range []string{"-1", "-1000000000000000", "1000000000000001", "10000000000000000"} {
		invalidInput(t, []byte("[[1],[[[1,1]]],"+v+"]"))
	}
}

func TestMalformedStructure(t *testing.T) {
	invalidInput(t, nil)
	for _, bad := range []string{
		"", "[]", "null", " ", "[[],[],0]", "[[1],[],0]", "[[1],[[]],0]",
		"[1,[[[1,0]]],0]", "[[[1]],[[[1,0]]],0]", "[[1],[[1,0]],0]",
		"[[1],[[[[1,0]]]],0]", "[[1],[[[1]]],0]", "[[1],[[[1,0,2]]],0]",
		"[[1],[[[1,0],[1,0]]],0]", "[[0,1],[[[1,0,0]]],0]",
		"[[0,1],[[[1,0],[1,0,2,3]]],0]", "[[0,1],[[[1,0,0],[1,0]]],0]",
		"[[1,],[[[1,0]]],0]", "[[1],[[[1,0],]],0]", "[[1],[[[1,0]],],0]",
		"[[1],[[[1,0,]]],0]", "[[1],[[[1,0]]],0,]", "[[1],[[[1,0]]],0,9]",
		"[[1],[[[1,0]]],0]null", "[[1],[[[1,0]]],0][]", "[[1],[[[1,0]]],0]\x00",
		"[[1],[[[1,0]]],0]\v", "\ufeff[[1],[[[1,0]]],0]", "[[1],/*x*/[[[1,0]]],0]",
		"[[1],[[[1,0]]],0]//", strings.Repeat("[", 65000) + strings.Repeat("]", 65000),
		"[[1],[" + strings.Repeat("[", 120000), strings.Repeat(" ", 131072),
	} {
		invalidInput(t, []byte(bad))
	}
	full := []byte("[[3,1],[[[1,0,1],[0,1,-2]],[[1,2,3],[4,5,6]]],1000]")
	for i, ch := range full {
		invalidInput(t, full[:i])
		if ch == ',' || ch == '[' || ch == ']' {
			copyOfInput := bytes.Clone(full)
			copyOfInput[i] = ' '
			invalidInput(t, copyOfInput)
		}
	}
}

func TestIndependentResults(t *testing.T) {
	raw := []byte("[[7],[[[2,9]],[[3,4]]],5]")
	first, schedule, _, ok := Read(raw)
	if !ok {
		t.Fatal("first read failed")
	}
	again, later, _, ok := Read(raw)
	if !ok {
		t.Fatal("second read failed")
	}
	clear(raw)
	first[0] = 0
	schedule[0][0][0] = -3
	if again[0] != 7 || later[0][0][0] != 2 || schedule[1][0][0] != 3 {
		t.Fatal("result storage is shared")
	}
}

func TestMinimumWidths(t *testing.T) {
	// At every dimension a matrix filled with single digits meets the
	// suffix bound exactly. No padding can hide an off-by-one calculation.
	for d := 1; d <= 16; d++ {
		state, schedule := sample(d, 16, 5)
		clear(state)
		for _, matrix := range schedule {
			for _, row := range matrix {
				clear(row)
			}
		}
		validInput(t, serialize(t, state, schedule, 0), state, schedule, 0)
	}
}

func TestTokenGaps(t *testing.T) {
	// Only four byte values may appear between the outer and state brackets.
	for v := 0; v <= 255; v++ {
		data := append([]byte{'[', byte(v)}, "[1],[[[0,0]]],0]"...)
		switch byte(v) {
		case ' ', '\t', '\n', '\r':
			validInput(t, data, []int64{1}, [][][]int64{{{0, 0}}}, 0)
		default:
			invalidInput(t, data)
		}
	}
}
