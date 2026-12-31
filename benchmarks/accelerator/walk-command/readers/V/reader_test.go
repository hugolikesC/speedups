package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func accept(t *testing.T, data []byte, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	before := bytes.Clone(data)
	gotNext, gotCost, gotQueries, ok := Read(data)
	if !bytes.Equal(before, data) {
		t.Fatal("input changed on success")
	}
	if !ok || gotNext == nil || gotCost == nil || gotQueries == nil ||
		!slices.Equal(gotNext, next) || !slices.Equal(gotCost, cost) || !slices.Equal(gotQueries, queries) {
		t.Fatalf("incorrect result for %d bytes starting %q", len(data), data[:min(96, len(data))])
	}
}

func reject(t *testing.T, data []byte) {
	t.Helper()
	before := bytes.Clone(data)
	n, c, q, ok := Read(data)
	if !bytes.Equal(before, data) {
		t.Fatal("input changed on failure")
	}
	if ok || n != nil || c != nil || q != nil {
		t.Fatalf("expected rejection with nil outputs for %d bytes starting %q", len(data), data[:min(96, len(data))])
	}
}

func serialize(t *testing.T, n []int, c []int64, q [][2]int64, spaced bool) []byte {
	t.Helper()
	fields := [3]any{n, c, q}
	var b []byte
	var err error
	if spaced {
		b, err = json.MarshalIndent(fields, "", "\t")
	} else {
		b, err = json.Marshal(fields)
	}
	if err != nil {
		t.Fatal(err)
	}
	return b
}

func TestExamples(t *testing.T) {
	accept(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	accept(t, []byte("[[-0],[-0],[[-0,-0]]]"), []int{0}, []int64{0}, [][2]int64{{0, 0}})
	accept(t, []byte(" \t[\r[1, -0]\n, [ 1000000,-1000000\r] , [\n [ 1\t, 1000000000000000 ] , [-0,-0], [1,1000000000000000] ] ]\t\n"),
		[]int{1, 0}, []int64{1000000, -1000000}, [][2]int64{{1, 1_000_000_000_000_000}, {0, 0}, {1, 1_000_000_000_000_000}})
	accept(t, []byte("[[1,0],[10,-2],[[0,8],[1,0]]]"), []int{1, 0}, []int64{10, -2}, [][2]int64{{0, 8}, {1, 0}})
	var powers [][2]int64
	for x := int64(1); x <= 1_000_000_000_000_000; x *= 10 {
		powers = append(powers, [2]int64{0, x})
	}
	n, c := []int{0}, []int64{-99}
	accept(t, serialize(t, n, c, powers, false), n, c, powers)
}

func TestGenerated(t *testing.T) {
	rng := rand.New(rand.NewSource(421))
	for trial := 0; trial < 640; trial++ {
		size := 1 + rng.Intn(70)
		n, c := make([]int, size), make([]int64, size)
		q := make([][2]int64, trial%43)
		for i := range n {
			n[i] = rng.Intn(size)
			c[i] = rng.Int63n(2_000_001) - 1_000_000
		}
		for i := range q {
			q[i] = [2]int64{int64(rng.Intn(size)), rng.Int63n(1_000_000_000_000_001)}
		}
		accept(t, serialize(t, n, c, q, trial%3 == 0), n, c, q)
	}
}

func TestMalformed(t *testing.T) {
	for _, s := range []string{
		"", "null", "[]", "[[],[],[]]", "[[0],[1]]", "[[0],[1],[],[]]",
		"[[0],[1],[]]0", "[[0],[1],[]][]", "[[0],[1],[]]\x00", "\xef\xbb\xbf[[0],[1],[]]",
		"[[0],[1],[],]", "[[0],[1],]", "[0,[1],[]]", "[[[0]],[1],[]]",
		"[[0][1],[]]", "[[0],[1][]]", "[[0],[1],null]", "[[0],[],[]]",
		"[[0],[1,2],[]]", "[[1,0],[1],[]]", "[[0,],[1],[]]", "[[0],[1,],[]]",
		"[[0],[1],[[0,1],]]", "[[0],[1],[[0,1,]]]", "[[0],[1],[[0]]]",
		"[[0],[1],[[]]]", "[[0],[1],[0,1]]", "[[0],[1],[[0,1,2]]]",
		"[[0],[1],[[[0,1]]]]", "[[0],[1],[[0 1]]]", "[[0],[1],[[0,1][0,1]]]",
		"[[0],[1],[[0,1],0]]", "[[0],[1],[[0,,1]]]", "[[0],[1],[[,1]]]",
		"[[0],[1],[[0,]]]", "[[0],/*comment*/[1],[]]", "[[0],[1],[]]//tail",
		"[[0],[1],[]]\v", "[[0],[1],[]]\f", "[[0],[1],[]]\u00a0",
		"[[1],[0],[]]", "[[-1],[1],[]]", "[[0,2],[1,2],[]]", "[[0],[1000001],[]]",
		"[[0],[-1000001],[]]", "[[0],[0],[[-1,0]]]", "[[0],[0],[[1,0]]]",
		"[[0],[0],[[0,-1]]]", "[[0],[0],[[0,1000000000000001]]]",
		"[[0],[0],[[0,10000000000000000]]]",
	} {
		reject(t, []byte(s))
	}

	specimen := []byte("[[1,0],[-1000000,9],[[1,1000000000000000],[0,-0]]]")
	for i := 0; i < len(specimen); i++ {
		reject(t, specimen[:i])
	}
	for _, bad := range []string{
		"", "-", "- 0", "-\t1", "--1", "+0", "+1", "00", "-00", "01", "-01", "0 0",
		"0.", ".0", "0e0", "0E+2", "0x0", "0_0", "0.0", "1.2", "true", "false", "null",
		"[]", "{}", "\"0\"", "٠", "\x000", "\v0", "0\f", "0/* */", "18446744073709551616",
		"-9223372036854775809", strings.Repeat("9", 1<<18), "-" + strings.Repeat("0", 1<<18),
	} {
		reject(t, []byte("[["+bad+"],[0],[]]"))
		reject(t, []byte("[[0],["+bad+"],[]]"))
		reject(t, []byte("[[0],[0],[["+bad+",0]]]"))
		reject(t, []byte("[[0],[0],[[0,"+bad+"]]]"))
	}
}

func TestCountLimits(t *testing.T) {
	const limit = 200000
	n := make([]int, limit+1)
	c := make([]int64, limit+1)
	q := make([][2]int64, limit+1)
	for i := range n {
		n[i] = i
		c[i] = int64(i) - 100000
		q[i] = [2]int64{int64(i), 1_000_000_000_000_000 - int64(i)}
	}
	for _, size := range []int{limit - 1, limit} {
		data := serialize(t, n[:size], c[:size], q[:size], false)
		accept(t, data, n[:size], c[:size], q[:size])
	}
	reject(t, serialize(t, n, c, q[:0], false))
	q[limit] = [2]int64{0, 0}
	reject(t, serialize(t, n[:limit], c[:limit], q, false))
	reject(t, serialize(t, n[:limit], c, q[:0], false))
	reject(t, serialize(t, n[:limit], c[:limit-1], q[:0], false))
}

func TestByteLimit(t *testing.T) {
	const limit = 16 << 20
	b := bytes.Repeat([]byte{' '}, limit+1)
	copy(b, "[[0],[-1],[]]")
	accept(t, b[:limit-1], []int{0}, []int64{-1}, [][2]int64{})
	accept(t, b[:limit], []int{0}, []int64{-1}, [][2]int64{})
	reject(t, b)
}

// Check the implementation's sizing strategy when byte count gives a poor
// prediction of both state and query counts.
func TestSeparateSizes(t *testing.T) {
	for _, sizes := range [][2]int{{1, 8192}, {8192, 1}, {128, 0}} {
		n, m := sizes[0], sizes[1]
		next := make([]int, n)
		cost := make([]int64, n)
		queries := make([][2]int64, m)
		for i := range next {
			next[i] = n - i - 1
			cost[i] = int64(i) - 7
		}
		for i := range queries {
			queries[i] = [2]int64{int64(i % n), int64(i)}
		}
		data := serialize(t, next, cost, queries, true)
		data = append(data, bytes.Repeat([]byte{'\t'}, 1<<16)...)
		accept(t, data, next, cost, queries)
		a, b, c, ok := Read(data)
		if !ok || cap(a) != n || cap(b) != n || cap(c) != m {
			t.Fatalf("capacities %d %d %d for %d states and %d queries", cap(a), cap(b), cap(c), n, m)
		}
	}
}
