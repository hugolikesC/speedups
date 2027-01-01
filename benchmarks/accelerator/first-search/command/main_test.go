package main

import (
	"bytes"
	"errors"
	"io"
	"math/rand/v2"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
)

func put(t *testing.T, base, name, content string) string {
	t.Helper()
	path := filepath.Join(base, name)
	if err := os.WriteFile(path, []byte(content), 0600); err != nil {
		t.Fatal(err)
	}
	return path
}

func TestOutput(t *testing.T) {
	d := t.TempDir()
	q := put(t, d, "queries", "a\r\nab\naba\na\n b \nX\n🟢")
	a := put(t, d, "one", "ababaa x\n🟢")
	b := put(t, d, "empty", "")
	c := put(t, d, "three", "A b XX")
	var out bytes.Buffer
	paths := []string{q, a, b, c, a}
	if e := run(paths, &out); e != nil {
		t.Fatal(e)
	}
	if out.String() != "[[1,2,3,4,7],[],[5,6],[1,2,3,4,7]]\n" {
		t.Fatal(out.String())
	}
	out.Reset()
	if e := run(append([]string{"--"}, paths...), &out); e != nil || out.String() != "[[1,2,3,4,7],[],[5,6],[1,2,3,4,7]]\n" {
		t.Fatal(e, out.String())
	}
	out.Reset()
	if e := output(&out, []string{"alpha", "beta"}, [][]byte{[]byte("🍎"), []byte("<q>"), []byte("🍎")}, []uint64{7, 0}, true); e != nil {
		t.Fatal(e)
	}
	if out.String() != `[{"file":"alpha","terms":["🍎","<q>","🍎"]},{"file":"beta","terms":[]}]`+"\n" {
		t.Fatal(out.String())
	}
	out.Reset()
	if e := run([]string{"--labels", q, a}, &out); e != nil || !strings.Contains(out.String(), `"terms":["a","ab","aba","a","🟢"]`) {
		t.Fatal(e, out.String())
	}
	bad := put(t, d, "bytes", "\xff\x00\n\x00\n")
	raw := put(t, d, "no-text", "x\xff\x00")
	out.Reset()
	if e := run([]string{bad, raw}, &out); e != nil || out.String() != "[[1,2]]\n" {
		t.Fatal(e, out.String())
	}
	if e := run([]string{"--labels", bad, raw}, io.Discard); e == nil {
		t.Fatal("bad utf8")
	}
}

func TestBounds(t *testing.T) {
	d := t.TempDir()
	q := put(t, d, "q", "one")
	p := put(t, d, "d", "two")
	for _, a := range [][]string{nil, {"--bad", q, p}, {q}, {d, p}, {q, d}, {q, p, p + "-absent"}, {p + "-absent", p}, make([]string, maxFiles+2)} {
		var buf bytes.Buffer
		if err := run(a, &buf); err == nil || buf.Len() != 0 {
			t.Fatal(a)
		}
	}
	for _, line := range []string{"", "\n", "\r\n", "test\n\n", "\nhi", strings.Repeat("a", 1025), strings.Repeat("n\n", maxWords+1), strings.Repeat(strings.Repeat("p", 1024)+"\n", 257)} {
		if _, e := terms([]byte(line), false); e == nil {
			t.Fatal(len(line))
		}
	}
	for _, line := range []string{"  ", "a\r", "a\r\n", strings.Repeat("z\n", maxWords), strings.Repeat(strings.Repeat("p", 1024)+"\n", 256)} {
		if _, e := terms([]byte(line), false); e != nil {
			t.Fatal(e)
		}
	}
	if _, e := readFile(p, 2); e == nil {
		t.Fatal("file limit")
	}
	if _, e := readFile(p, 3); e != nil {
		t.Fatal(e)
	}
	if e := os.Truncate(p, maxFile+1); e != nil {
		t.Fatal(e)
	}
	if e := run([]string{q, p}, io.Discard); e == nil {
		t.Fatal("oversized file")
	}
	if e := output(io.Discard, []string{"x"}, [][]byte{[]byte("a")}, []uint64{2}, false); e == nil {
		t.Fatal("padding")
	}
	if e := output(io.Discard, []string{"x"}, [][]byte{[]byte("a")}, nil, false); e == nil {
		t.Fatal("shape")
	}
	for _, option := range []string{"-h", "--help", "--version"} {
		if e := run([]string{option}, io.Discard); e != nil {
			t.Fatal(e)
		}
	}
	if e := run([]string{q, q}, broken{}); e == nil {
		t.Fatal("writer error")
	}
}

type broken struct{}

func (broken) Write([]byte) (int, error) { return 0, errors.New("write failed") }

func verify(t *testing.T, files, words [][]byte) {
	t.Helper()
	got := matchBY(files, words)
	stride := (len(words) + 63) / 64
	want := make([]uint64, len(files)*stride)
	for i, f := range files {
		for j, w := range words {
			if bytes.Contains(f, w) {
				want[i*stride+j/64] |= uint64(1) << (j % 64)
			}
		}
	}
	if !slices.Equal(want, got) {
		t.Fatalf("wrong result with %d files, %d terms", len(files), len(words))
	}
}

func TestCompare(t *testing.T) {
	r := rand.New(rand.NewPCG(112358, 75025))
	for i := 0; i < 220; i++ {
		alphabet := 1 << uint(1+r.IntN(8))
		data := func(n int) []byte {
			s := make([]byte, n)
			for j := range s {
				s[j] = byte(r.IntN(alphabet))
			}
			return s
		}
		files := make([][]byte, 2+r.IntN(14))
		words := make([][]byte, 13+r.IntN(198))
		for j := range files {
			files[j] = data(r.IntN(4800))
		}
		for j := range words {
			words[j] = data(1 + r.IntN(30))
			f := files[r.IntN(len(files))]
			if j > 1 && j%6 == 0 {
				words[j] = words[r.IntN(j)]
			} else if len(f) >= len(words[j]) && j%2 == 1 {
				start := r.IntN(len(f) - len(words[j]) + 1)
				words[j] = f[start : start+len(words[j])]
			}
		}
		verify(t, files, words)
	}
}

func TestLimits(t *testing.T) {
	words := make([][]byte, maxWords)
	for i := range words {
		words[i] = bytes.Repeat([]byte{byte(i >> 8), byte(i)}, 32)
	}
	verify(t, [][]byte{nil, bytes.Repeat([]byte{0}, 2400), bytes.Join(words[4000:], nil)}, words)
	batch := make([][]byte, maxFiles)
	sample := bytes.Repeat([]byte{1, 6, 7}, 22)
	for i := range batch {
		if i%3 != 0 {
			batch[i] = sample
		}
	}
	verify(t, batch, append(words[:45], []byte{1}, []byte{6, 7}, []byte{1, 6, 7}, []byte{7}))
	line := bytes.Repeat([]byte{'x'}, maxFile)
	line[maxFile-1] = 'y'
	verify(t, [][]byte{line}, [][]byte{[]byte("x"), []byte("xy"), []byte("y"), []byte("yx")})
}
