package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func encode(t *testing.T, state []int64, matrices [][][]int64, ticks int64) []byte {
	t.Helper()
	src, err := json.Marshal([3]any{state, matrices, ticks})
	if err != nil {
		t.Fatal(err)
	}
	return src
}

func accepted(t *testing.T, src []byte, state []int64, matrices [][][]int64, ticks int64) ([]int64, [][][]int64) {
	t.Helper()
	before := bytes.Clone(src)
	s, m, k, ok := Read(src)
	if !bytes.Equal(src, before) {
		t.Fatal("valid input modified")
	}
	if !ok || k != ticks || !slices.Equal(s, state) || len(m) != len(matrices) {
		t.Fatalf("unexpected parse of %q", src[:min(len(src), 96)])
	}
	if cap(s) != len(s) || cap(m) != len(m) {
		t.Fatal("uncapped state or schedule")
	}
	for i, matrix := range m {
		if len(matrix) != len(matrices[i]) || cap(matrix) != len(matrix) {
			t.Fatalf("bad matrix shape at %d", i)
		}
		for j, row := range matrix {
			if !slices.Equal(row, matrices[i][j]) || cap(row) != len(row) {
				t.Fatalf("bad row at matrix %d row %d", i, j)
			}
		}
	}
	return s, m
}

func rejected(t *testing.T, src []byte) {
	t.Helper()
	before := bytes.Clone(src)
	s, m, k, ok := Read(src)
	if !bytes.Equal(src, before) {
		t.Fatal("malformed input modified")
	}
	if ok || s != nil || m != nil || k != 0 {
		t.Fatalf("accepted or returned partial output for %q", src[:min(len(src), 96)])
	}
}

func sample(d, m int, value func() int64) ([]int64, [][][]int64) {
	state := make([]int64, d)
	mats := make([][][]int64, m)
	for i := range state {
		state[i] = value()
	}
	for i := range mats {
		mats[i] = make([][]int64, d)
		for j := range mats[i] {
			row := make([]int64, d+1)
			for col := range row {
				row[col] = value()
			}
			mats[i][j] = row
		}
	}
	return state, mats
}

func TestKnownInputs(t *testing.T) {
	accepted(t, []byte("[[0],[[[0,0]]],0]"), []int64{0}, [][][]int64{{{0, 0}}}, 0)
	accepted(t, []byte("[[3,1],[[[1,0,1],[0,1,-2]]],1000]"),
		[]int64{3, 1}, [][][]int64{{{1, 0, 1}, {0, 1, -2}}}, 1000)
	accepted(t, []byte(" \r[ [-0], \n[ [[-0, 0 ]],\t[[ 7 , -0 ]] ], -0 ]\r\n"),
		[]int64{0}, [][][]int64{{{0, 0}}, {{7, 0}}}, 0)
	accepted(t, []byte("[[-1000000],[[[1000000,-1000000]]],1000000000000000]"),
		[]int64{-1000000}, [][][]int64{{{1000000, -1000000}}}, 1_000_000_000_000_000)
}

func TestGeneratedInputs(t *testing.T) {
	rng := rand.New(rand.NewSource(8453))
	value := func() int64 {
		switch rng.Intn(6) {
		case 0:
			return -1_000_000
		case 1:
			return 1_000_000
		case 2, 3:
			return rng.Int63n(10)
		default:
			return rng.Int63n(2_000_001) - 1_000_000
		}
	}
	// 600 small jobs, independently serialized by the JSON library.
	for d := 1; d <= 5; d++ {
		for m := 1; m <= 5; m++ {
			for trial := 0; trial < 24; trial++ {
				state, mats := sample(d, m, value)
				ticks := rng.Int63n(1_000_000_000_000_001)
				src := encode(t, state, mats, ticks)
				switch trial % 3 {
				case 1:
					src = bytes.ReplaceAll(src, []byte(","), []byte(" \t,\r\n"))
				case 2:
					var pretty bytes.Buffer
					if err := json.Indent(&pretty, src, "", "\t"); err != nil {
						t.Fatal(err)
					}
					src = pretty.Bytes()
				}
				accepted(t, src, state, mats, ticks)
			}
		}
	}
}

func TestScheduleShapes(t *testing.T) {
	zero := func() int64 { return 0 }
	// Shortest possible serialization for every legal shape.
	for d := 1; d <= 16; d++ {
		for m := 1; m <= 16; m++ {
			state, mats := sample(d, m, zero)
			accepted(t, encode(t, state, mats, 0), state, mats, 0)
		}
	}
	v := int64(1_000_000)
	state, mats := sample(16, 16, func() int64 {
		v = -v
		return v
	})
	accepted(t, encode(t, state, mats, 1_000_000_000_000_000), state, mats, 1_000_000_000_000_000)
	for _, shape := range [][2]int{{17, 1}, {1, 17}, {16, 17}, {17, 16}} {
		state, mats := sample(shape[0], shape[1], zero)
		rejected(t, encode(t, state, mats, 0))
	}
}

func TestOutputIsolation(t *testing.T) {
	for _, shape := range [][2]int{{1, 1}, {1, 2}, {2, 1}, {2, 2}, {16, 16}} {
		var v int64
		state, matrices := sample(shape[0], shape[1], func() int64 {
			v++
			return v
		})
		src := encode(t, state, matrices, 7)
		a, b := accepted(t, src, state, matrices, 7)
		c, d := accepted(t, src, state, matrices, 7)
		before := bytes.Clone(src)
		// Grow each level, then change its first original cell.
		_ = append(a, 999)
		_ = append(b[0][0], 999)
		_ = append(b[0], []int64{999})
		_ = append(b, [][]int64{{999}})
		a[0] = -1
		b[0][0][0] = -2
		if !bytes.Equal(src, before) || !bytes.Equal(encode(t, c, d, 7), before) {
			t.Fatal("a result aliases the input or another call")
		}
		state[0], matrices[0][0][0] = -1, -2
		if !bytes.Equal(encode(t, a, b, 7), encode(t, state, matrices, 7)) {
			t.Fatal("a write escaped its row")
		}
	}
}

func TestSingleByteFields(t *testing.T) {
	// The matrix shortcut and the general decoder must accept exactly the
	// same ASCII digits when one byte is available for the entire field.
	raw := []byte("[[0],[[[0,0]]],0]")
	field := 0
	for pos, c := range raw {
		if c != '0' {
			continue
		}
		for i := 0; i < 256; i++ {
			src := bytes.Clone(raw)
			src[pos] = byte(i)
			if i < '0' || i > '9' {
				rejected(t, src)
				continue
			}
			var want [4]int64
			want[field] = int64(i - '0')
			accepted(t, src, want[:1], [][][]int64{{want[1:3]}}, want[3])
		}
		field++
	}
}

func TestInvalidNumbers(t *testing.T) {
	for _, bad := range []string{
		"", "-", "--1", "+1", "- 1", "-\t0", "00", "-00", "02", "-01", "0.0", "1.", ".1",
		"0E0", "-2e1", "1_0", "0x1", "1 0", "true", "null", "NaN", "０", "\"0\"", "[]",
		"1/*x*/", "9223372036854775808", "-18446744073709551616", strings.Repeat("9", 96000),
	} {
		for _, form := range []string{
			"[[?],[[[0,0]]],0]", "[[0],[[[?,0]]],0]", "[[0],[[[0,?]]],0]", "[[0],[[[0,0]]],?]",
		} {
			rejected(t, []byte(strings.Replace(form, "?", bad, 1)))
		}
	}
	for _, bad := range []string{"1000001", "-1000001"} {
		rejected(t, []byte("[["+bad+"],[[[0,0]]],0]"))
		rejected(t, []byte("[[0],[[["+bad+",0]]],0]"))
		rejected(t, []byte("[[0],[[[0,"+bad+"]]],0]"))
	}
	for _, bad := range []string{"-1", "-1000000000000000", "1000000000000001"} {
		rejected(t, []byte("[[0],[[[0,0]]],"+bad+"]"))
	}
}

func TestMalformedArrays(t *testing.T) {
	rejected(t, nil)
	for _, src := range []string{
		"{}", "[]", "[[],[[[1,0]]],0]", "[[0],[],1000000000]", "[[0],[[]],1000000000]",
		"[[0],[[[]]],1000000000]", "[[0],[[1,2]],1000000000]", "[[0],[[[[1,2]]]],0]",
		"[[0],[[[1]]],12345]", "[[0],[[[1,2,3]]],0]", "[[0],[[[1,2],[3,4]]],0]",
		"[[0,0],[[[1,2,3]]],123456789]", "[[0,0],[[[1,2],[3,4]]],123456789]",
		"[[0,0],[[[1,2,3]],[[4,5,6],[7,8,9],[1,2,3]]],0]",
		"[[0,],[[[1,2]]],0]", "[[0],[[[1,2,]]],0]", "[[0],[[[1,2],]],0]",
		"[[0],[[[1,2]],],0]", "[[0],[[[1,2]]],0,]", "[[0],[[[1,2]]],0,0]",
		"[[0],[[[1,2]]],[]]", "[[0],[[[1,2]]],0][]", "[[0],[[[1,2]]],0]//x",
		"[[0],[[[1,2]][[3,4]]],0]", "[[0],[[[1,2]]] 0]", "[[0] [[[1,2]]],0]",
	} {
		rejected(t, []byte(src))
	}
}

func TestTruncationAndPunctuation(t *testing.T) {
	src := []byte("[[3,1],[[[1,0,1],[0,1,-2]],[[3,-1,4],[0,2,-0]]],1000000000000000]")
	for i, b := range src {
		rejected(t, src[:i])
		if b == '[' || b == ']' || b == ',' {
			altered := bytes.Clone(src)
			altered[i] = ':'
			rejected(t, altered)
		}
	}
	for b := 0; b < 256; b++ {
		for _, i := range []int{0, 1, len(src)} {
			buf := make([]byte, 0, len(src)+1)
			buf = append(buf, src[:i]...)
			buf = append(buf, byte(b))
			buf = append(buf, src[i:]...)
			switch b {
			case ' ', '\n', '\r', '\t':
				accepted(t, buf, []int64{3, 1}, [][][]int64{{{1, 0, 1}, {0, 1, -2}}, {{3, -1, 4}, {0, 2, 0}}}, 1_000_000_000_000_000)
			default:
				rejected(t, buf)
			}
		}
	}
}

func TestByteLimit(t *testing.T) {
	const limit = 128 << 10
	src := bytes.Repeat([]byte{' '}, limit+1)
	copy(src, "[[0],[[[0,0]]],0]")
	for _, n := range []int{limit - 1, limit} {
		accepted(t, src[:n], []int64{0}, [][][]int64{{{0, 0}}}, 0)
	}
	rejected(t, src)
}
