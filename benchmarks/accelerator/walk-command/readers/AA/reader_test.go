package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func checkWorkflow(t *testing.T, data []byte, next []int, costs []int64, queries [][2]int64) {
	t.Helper()
	before := bytes.Clone(data)
	x, c, q, ok := Read(data)
	if !bytes.Equal(data, before) {
		t.Fatal("reader changed the input")
	}
	if !ok || q == nil || !slices.Equal(x, next) || !slices.Equal(c, costs) || !slices.Equal(q, queries) {
		t.Fatalf("incorrect result for %d bytes beginning %q, got success %v and lengths %d %d %d", len(data), data[:min(90, len(data))], ok, len(x), len(c), len(q))
	}
}

func rejectWorkflow(t *testing.T, data []byte) {
	t.Helper()
	before := bytes.Clone(data)
	x, c, q, ok := Read(data)
	if !bytes.Equal(data, before) {
		t.Fatal("reader changed a malformed input")
	}
	if ok || x != nil || c != nil || q != nil {
		t.Fatalf("expected nil results and failure for %d bytes beginning %q", len(data), data[:min(90, len(data))])
	}
}

func serializeWorkflow(t *testing.T, next []int, costs []int64, queries [][2]int64) []byte {
	t.Helper()
	raw, err := json.Marshal([]any{next, costs, queries})
	if err != nil {
		t.Fatal(err)
	}
	return raw
}

func TestWorkflowExamples(t *testing.T) {
	checkWorkflow(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	checkWorkflow(t, []byte("[[1,0],[10,-2],[[0,8],[1,0]]]"), []int{1, 0}, []int64{10, -2}, [][2]int64{{0, 8}, {1, 0}})
	checkWorkflow(t, []byte(" \t[ [ -0 ] ,\r[ -0 ] ,\n[ [ -0 , -0 ] ] ] \n"), []int{0}, []int64{0}, [][2]int64{{0, 0}})
	checkWorkflow(t, []byte("[[1,1],[-1000000,1000000],[[1,1000000000000000],[0,999999999999999]]]"), []int{1, 1}, []int64{-1000000, 1000000}, [][2]int64{{1, 1_000_000_000_000_000}, {0, 999_999_999_999_999}})
	// Cross every decimal width, including the boundaries of four-digit groups.
	var pairs [][2]int64
	for p := int64(1); p <= 1_000_000_000_000_000; p *= 10 {
		pairs = append(pairs, [2]int64{0, p - 1}, [2]int64{0, p})
	}
	next, costs := []int{0}, []int64{-1}
	checkWorkflow(t, serializeWorkflow(t, next, costs, pairs), next, costs, pairs)
}

func TestWorkflowGenerated(t *testing.T) {
	rng := rand.New(rand.NewSource(4381))
	gaps := []string{"", " ", "\r\n", "\t", " \n\t\r"}
	for trial := 0; trial < 640; trial++ {
		n := 1 + rng.Intn(48)
		next := make([]int, n)
		costs := make([]int64, n)
		queries := make([][2]int64, trial%37)
		for i := range next {
			next[i] = rng.Intn(n)
			costs[i] = int64(rng.Intn(2_000_001) - 1_000_000)
		}
		for i := range queries {
			ticks := rng.Int63n(1_000_000_000_000_001)
			if i%3 == 0 {
				ticks = int64(rng.Intn(1000))
			}
			queries[i] = [2]int64{int64(rng.Intn(n)), ticks}
		}
		raw := serializeWorkflow(t, next, costs, queries)
		if trial%2 != 0 {
			// Vary gaps only at token boundaries in these numeric arrays.
			spaced := []byte("\t")
			for _, b := range raw {
				switch b {
				case '[', ']', ',':
					spaced = append(spaced, gaps[rng.Intn(len(gaps))]...)
					spaced = append(spaced, b)
					spaced = append(spaced, gaps[rng.Intn(len(gaps))]...)
				default:
					spaced = append(spaced, b)
				}
			}
			raw = spaced
		}
		checkWorkflow(t, raw, next, costs, queries)
	}
}

func TestWorkflowRejectsStructureAndRanges(t *testing.T) {
	rejectWorkflow(t, nil)
	for _, s := range []string{
		"", "[]", "[[],[],[]]", "[[0],[0]]", "[[0],[0],[],[]]", "[[0],[0],[],]",
		"[[0][0],[]]", "[[0],[0][]]", "[[0],,[0],[]]", "[0,[0],[]]", "[[0],0,[]]",
		"[[0],[0],null]", "[[0,],[0],[]]", "[[,0],[0],[]]", "[[0],[0,],[]]",
		"[[0],[],[]]", "[[0],[0,0],[]]", "[[0,1],[0],[]]", "[[0,1],[0,0,0],[]]",
		"[[0],[0],[,]]", "[[0],[0],[[]]]", "[[0],[0],[0,0]]", "[[0],[0],[[0]]]",
		"[[0],[0],[[0,0,0]]]", "[[0],[0],[[0,0],]]", "[[0],[0],[[0,0][0,1]]]",
		"[[0],[0],[[[0,0]]]]", "[[0],[0],[[0,0],1]]", "[[0],[0],[[0,0,]]]",
		"[[0],[0],[[0 0]]]", "[[0],[0],[]]]", "[[0],[0],[]][]", "[[0],[0],[]]x",
		"[[0],[0],[]]//x", "[[0],/*x*/[0],[]]", "\xef\xbb\xbf[[0],[0],[]]",
		"[[0],[0],[]]\x00", "[[0],\v[0],[]]", "[[0],[0],\f[]]", "[[0],[0],[]]\u00a0",
		"[[1],[0],[]]", "[[-1],[0],[]]", "[[0,2],[0,0],[]]", "[[0],[-1000001],[]]",
		"[[0],[1000001],[]]", "[[0],[0],[[1,0]]]", "[[0],[0],[[-1,0]]]",
		"[[0],[0],[[0,-1]]]", "[[0],[0],[[0,1000000000000001]]]",
		"[[0],[0],[[0,9999999999999999]]]", "[[0],[0],[[0,10000000000000000]]]",
	} {
		rejectWorkflow(t, []byte(s))
	}
	valid := []byte(" \n[[1,0],[0,-1000000],[[1,123456789012345],[0,-0]]]")
	for i := 0; i < len(valid); i++ {
		rejectWorkflow(t, valid[:i:i])
	}
}

func TestWorkflowRejectsNumberSyntax(t *testing.T) {
	for _, token := range []string{
		"", "+0", "00", "-00", "-01", "01", "-", "--0", "- 0", "-\t0", "0 1",
		"0.", ".0", "-0.0", "0e0", "0E+1", "1_0", "0x0", "null", "false", "\"0\"",
		"[]", "{}", "０", "\xff", "0\x00", "9223372036854775808", "-9223372036854775809",
		"18446744073709551616", strings.Repeat("9", 100_000), "-" + strings.Repeat("0", 100_000),
	} {
		rejectWorkflow(t, []byte("[["+token+"],[0],[]]"))
		rejectWorkflow(t, []byte("[[0],["+token+"],[]]"))
		rejectWorkflow(t, []byte("[[0],[0],[["+token+",0]]]"))
		rejectWorkflow(t, []byte("[[0],[0],[[0,"+token+"]]]"))
	}
}

func TestWorkflowByteClasses(t *testing.T) {
	// A byte between the first comma and the costs must be JSON whitespace.
	for b := 0; b < 256; b++ {
		raw := []byte("[[0], [0],[]]")
		raw[5] = byte(b)
		switch b {
		case ' ', '\n', '\r', '\t':
			checkWorkflow(t, raw, []int{0}, []int64{0}, [][2]int64{})
		default:
			rejectWorkflow(t, raw)
		}
	}
	// Exercise both sides of the ASCII digit range at every tick position.
	const prefix = "[[0],[0],[[0,"
	for i := 0; i < 16; i++ {
		for _, b := range []byte{'/', ':', 0, 0xff} {
			raw := []byte(prefix + "1000000000000000]]]")
			raw[len(prefix)+i] = b
			rejectWorkflow(t, raw)
		}
	}
}

func TestWorkflowItemLimits(t *testing.T) {
	const n = 200_000
	next := make([]int, n)
	costs := make([]int64, n)
	queries := make([][2]int64, n)
	for i := range next {
		next[i] = n - 1 - i
		costs[i] = int64(i) - 100_000
		queries[i] = [2]int64{int64(i), 1_000_000_000_000_000 - int64(i)}
	}
	checkWorkflow(t, serializeWorkflow(t, next, costs, queries), next, costs, queries)
	tooMany := strings.Repeat("0,", n) + "0"
	rejectWorkflow(t, []byte("[["+tooMany+"],["+tooMany+"],[]]"))
	rejectWorkflow(t, []byte("[[0],[0],["+strings.Repeat("[0,0],", n)+"[0,0]]]"))
}

func TestWorkflowByteLimits(t *testing.T) {
	const limit = 16 << 20
	raw := bytes.Repeat([]byte{' '}, limit+1)
	copy(raw, "[[0],[0],[]]")
	checkWorkflow(t, raw[:limit:limit], []int{0}, []int64{0}, [][2]int64{})
	rejectWorkflow(t, raw)
}
