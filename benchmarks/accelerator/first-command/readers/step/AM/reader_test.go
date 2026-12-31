package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

type fixture struct {
	state    []int64
	schedule [][][]int64
	ticks    int64
}

func scalar(state, multiplier, offset, ticks int64) fixture {
	return fixture{[]int64{state}, [][][]int64{{{multiplier, offset}}}, ticks}
}

func serialized(t *testing.T, sample fixture) []byte {
	t.Helper()
	b, err := json.Marshal([3]any{sample.state, sample.schedule, sample.ticks})
	if err != nil {
		t.Fatal(err)
	}
	return b
}

func accept(t *testing.T, b []byte, want fixture) {
	t.Helper()
	original := bytes.Clone(b)
	state, schedule, ticks, ok := Read(b)
	if !bytes.Equal(b, original) {
		t.Fatal("reader changed a valid input")
	}
	if !ok || !slices.Equal(state, want.state) || ticks != want.ticks ||
		len(schedule) != len(want.schedule) {
		t.Fatalf("wrong result for input beginning %q", b[:min(96, len(b))])
	}
	for i, matrix := range want.schedule {
		if len(schedule[i]) != len(matrix) {
			t.Fatalf("wrong row count for matrix %d", i)
		}
		for j, row := range matrix {
			if !slices.Equal(schedule[i][j], row) {
				t.Fatalf("matrix %d row %d got %v, want %v", i, j, schedule[i][j], row)
			}
		}
	}
}

func reject(t *testing.T, b []byte) {
	t.Helper()
	original := bytes.Clone(b)
	state, schedule, ticks, ok := Read(b)
	if !bytes.Equal(b, original) {
		t.Fatal("reader changed an invalid input")
	}
	if ok || state != nil || schedule != nil || ticks != 0 {
		t.Fatalf("invalid input returned data or success for %q", b[:min(96, len(b))])
	}
}

func TestExamples(t *testing.T) {
	accept(t, []byte("[[0],[[[0,0]]],0]"), scalar(0, 0, 0, 0))
	accept(t, []byte("[[-0],[[[-0,-0]]],-0]"), scalar(0, 0, 0, 0))
	accept(t, []byte("[[3,1],[[[1,0,1],[0,1,-2]]],1000]"),
		fixture{[]int64{3, 1}, [][][]int64{{{1, 0, 1}, {0, 1, -2}}}, 1000})
	accept(t, []byte("\n [\r[ -1000000 ], [\t[ [ -0 , 1000000\t] ]\r ] , 1000000000000000 ] \t"),
		scalar(-1000000, 0, 1000000, 1000000000000000))
	accept(t, []byte("[[7],[[[-1,9]],[[1,-9]]],100]"),
		fixture{[]int64{7}, [][][]int64{{{-1, 9}}, {{1, -9}}}, 100})
}

func entry(k int) int64 {
	switch k % 13 {
	case 0, 2, 5:
		return 0
	case 1:
		return 1
	case 3:
		return -1
	case 4:
		return 1000000
	case 6:
		return -1000000
	case 7:
		return 9
	case 8:
		return -9
	default:
		return (int64(k)*32452843)%2000001 - 1000000
	}
}

func generated(d, count, seed int) fixture {
	data := fixture{
		state:    make([]int64, d),
		schedule: make([][][]int64, count),
		ticks:    (int64(seed) * 813277177171) % 1000000000000001,
	}
	k := seed * 103
	for i := range data.state {
		data.state[i] = entry(k)
		k++
	}
	for i := range data.schedule {
		data.schedule[i] = make([][]int64, d)
		for j := range data.schedule[i] {
			row := make([]int64, d+1)
			for column := range row {
				row[column] = entry(k)
				k++
			}
			data.schedule[i][j] = row
		}
	}
	return data
}

func TestKnownSerializations(t *testing.T) {
	for i := 0; i < 640; i++ {
		want := generated(i%7+1, (i/7)%5+1, i)
		raw := serialized(t, want)
		accept(t, raw, want)
		if i%4 == 0 {
			var spaced []byte
			for _, c := range raw {
				switch c {
				case '[', ']', ',':
					spaced = append(spaced, '\t', ' ', c, '\n', '\r')
				default:
					spaced = append(spaced, c)
				}
			}
			accept(t, spaced, want)
		}
	}
}

func TestWidths(t *testing.T) {
	for power := int64(1); power <= 1000000; power *= 10 {
		for _, k := range []int64{-power, 1 - power, power - 1, power} {
			want := scalar(k, -k, k, power)
			accept(t, serialized(t, want), want)
		}
	}
	for power := int64(1); power <= 1000000000000000; power *= 10 {
		for _, ticks := range []int64{power - 1, power} {
			want := scalar(0, 1, -1, ticks)
			accept(t, serialized(t, want), want)
		}
	}
	for _, k := range []int64{-1000001, 1000001, -10000000, 10000000} {
		reject(t, serialized(t, scalar(k, 0, 0, 0)))
		reject(t, serialized(t, scalar(0, k, 0, 0)))
		reject(t, serialized(t, scalar(0, 0, k, 0)))
	}
	for _, k := range []int64{-1, 1000000000000001, 9999999999999999, 10000000000000000} {
		reject(t, serialized(t, scalar(0, 0, 0, k)))
	}
}

func TestShapeBounds(t *testing.T) {
	for _, d := range []int{1, 2, 8, 15, 16} {
		for _, m := range []int{1, 2, 15, 16} {
			good := generated(d, m, 3*d+m)
			accept(t, serialized(t, good), good)
			// All single-digit zeros give the shortest possible encoding.
			clear(good.state)
			good.ticks = 0
			for _, matrix := range good.schedule {
				for _, row := range matrix {
					clear(row)
				}
			}
			accept(t, serialized(t, good), good)
		}
	}
	for _, shape := range [][2]int{{0, 1}, {1, 0}, {17, 1}, {1, 17}, {16, 17}, {17, 16}} {
		reject(t, serialized(t, generated(shape[0], shape[1], 11)))
	}
	for _, d := range []int{1, 5, 16} {
		for _, width := range []int{d, d + 2} {
			bad := generated(d, 2, 51)
			bad.schedule[1][d-1] = make([]int64, width)
			reject(t, serialized(t, bad))
		}
		// Keep the total bracket count unchanged while moving one row.
		bad := generated(d, 2, 81)
		moved := bad.schedule[0][d-1]
		bad.schedule[0] = bad.schedule[0][:d-1]
		bad.schedule[1] = append(bad.schedule[1], moved)
		reject(t, serialized(t, bad))
	}
}

func TestSeparateCalls(t *testing.T) {
	want := generated(2, 2, 12)
	raw := serialized(t, want)
	original := bytes.Clone(raw)
	state, schedule, _, ok := Read(raw)
	if !ok {
		t.Fatal("unexpected rejection")
	}
	state[0]++
	schedule[0][0][0]++
	if !bytes.Equal(raw, original) {
		t.Fatal("changing the result altered the input")
	}
	accept(t, raw, want)
}

func fields(state, a, b, ticks string) []byte {
	return []byte("[[" + state + "],[[[" + a + "," + b + "]]]," + ticks + "]")
}

func TestMalformedNumbers(t *testing.T) {
	for _, tok := range []string{
		"", "-", "--1", "+0", "- 1", "-\t0", "00", "-00", "01", "-01", "1 2",
		"1.0", "1.", ".5", "0e0", "1E+1", "-1.2", "1_0", "0x0", "\"0\"",
		"true", "null", "{}", "[]", "０", "NaN", "0/*x*/", "0\v", "\f0", "\u00a00",
		"9223372036854775808", "-9223372036854775809", "18446744073709551616",
		strings.Repeat("9", 100000), "-" + strings.Repeat("0", 100000),
	} {
		reject(t, fields(tok, "0", "0", "0"))
		reject(t, fields("0", tok, "0", "0"))
		reject(t, fields("0", "0", tok, "0"))
		reject(t, fields("0", "0", "0", tok))
	}
}

func TestCompactBytes(t *testing.T) {
	// Both row delimiters must reject every non-digit in the fast path.
	for v := 0; v < 256; v++ {
		c := byte(v)
		token := string([]byte{c})
		if c < '0' || c > '9' {
			reject(t, fields("0", token, "0", "0"))
			reject(t, fields("0", "1", "-"+token, "0"))
		} else {
			x := int64(c - '0')
			accept(t, fields("0", token, "-"+token, "0"), scalar(0, x, -x, 0))
		}
	}
}

func TestStructure(t *testing.T) {
	reject(t, nil)
	for _, bad := range []string{
		"", " ", "[]", "null", "{}", "[[],[[[0,0]]],0]", "[[0],[],0]",
		"[[0],[[]],0]", "[[0],[[[]]],0]", "[[0],[[0,0]],0]", "[[0],[[[[0,0]]]],0]",
		"[[[0]],[[[0,0]]],0]", "[[0],[[[0,0]]],[0]]", "[[0],[[[0,0]]]]",
		"[[0],[[[0,0]]],0,0]", "[[0],[[[0,0]]],0,]", "[[0],[[[0,0]]],0]]",
		"[[0] [[[0,0]]],0]", "[[0],[[[0,0]]] 0]", "[[0],[[[0 0]]],0]",
		"[[0,],[[[0,0]]],0]", "[[0],[[[0,0,]]],0]", "[[0],[[[0,0],]],0]",
		"[[0],[[[0,0]],],0]", "[[0],[[[0,,0]]],0]", "[[0],[[[0,0]][[1,1]]],0]",
		"[[0],[[[0,0]],,[[1,1]]],0]", "[[1,2],[[[1,2,3][4,5,6]]],0]",
		"[[0],[[[0,0]]],0]x", "[[0],[[[0,0]]],0] []", "[[0],[[[0,0]]],0]\x00",
		"\ufeff[[0],[[[0,0]]],0]", "[[0],/*comment*/[[[0,0]]],0]", "[[0],[[[0,0]]],0]//end",
		"[[0]," + strings.Repeat("[", 60000) + strings.Repeat("]", 60000) + ",0]",
	} {
		reject(t, []byte(bad))
	}
}

func TestTruncations(t *testing.T) {
	b := serialized(t, generated(3, 2, 81))
	for i := range b {
		reject(t, b[:i:i])
	}
}

func TestByteLimit(t *testing.T) {
	const limit = 128 << 10
	b := bytes.Repeat([]byte{' '}, limit+1)
	copy(b, "[[0],[[[0,0]]],0]")
	accept(t, b[:limit-1], scalar(0, 0, 0, 0))
	accept(t, b[:limit], scalar(0, 0, 0, 0))
	reject(t, b)
}
