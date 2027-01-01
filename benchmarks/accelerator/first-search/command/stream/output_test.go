package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"math/rand/v2"
	"strings"
	"testing"
	"unicode/utf8"
)

type shortWriter struct{}

func (shortWriter) Write(b []byte) (int, error) { return len(b) - 1, nil }

type counter struct {
	n, largest, writes int
	failAfter          int
}

func (c *counter) Write(p []byte) (int, error) {
	c.writes++
	if c.failAfter > 0 && c.writes > c.failAfter {
		return 0, errors.New("stop")
	}
	c.n += len(p)
	c.largest = max(c.largest, len(p))
	return len(p), nil
}

func TestChunkLimit(t *testing.T) {
	words := make([][]byte, 4096)
	for i := range words {
		words[i] = []byte("q")
	}
	paths := make([]string, 2000)
	matches := make([]uint64, len(paths)*64)
	for i := range matches {
		matches[i] = ^uint64(0)
	}
	var c counter
	if e := output(&c, paths, words, matches, false); e != nil {
		t.Fatal(e)
	}
	var one bytes.Buffer
	if e := output(&one, paths[:1], words, matches[:64], false); e != nil {
		t.Fatal(e)
	}
	if c.n != (one.Len()-2)*len(paths)+2 || c.writes < 100 || c.largest > flushAt+5*maxWords+4 {
		t.Fatal(c)
	}
	c = counter{}
	if e := output(&c, paths, words, matches, true); e == nil || c.n != 0 {
		t.Fatal(c, e)
	}
	if err := output(shortWriter{}, paths[:1], words, matches[:64], false); !errors.Is(err, io.ErrShortWrite) {
		t.Fatal(err)
	}
	for _, labels := range []bool{false, true} {
		c = counter{failAfter: 1}
		if e := output(&c, paths[:16], words, matches[:16*64], labels); e == nil || c.writes != 2 {
			t.Fatal(e, c)
		}
	}
}
func TestRejectBeforeWrite(t *testing.T) {
	c := counter{}
	paths := make([]string, 9000)
	words := [][]byte{[]byte("a"), []byte("b")}
	data := make([]uint64, len(paths))
	for i := range data {
		data[i] = 3
	}
	data[len(data)-1] = 4
	for _, labels := range []bool{true, false} {
		if e := output(&c, paths, words, data, labels); e == nil || c.n != 0 {
			t.Fatal(e, c)
		}
	}
}

func TestQuoted(t *testing.T) {
	rng := rand.New(rand.NewPCG(575027, 44667))
	text := "\"\\<>&/\u2028\u2029🌱π\u0000\t\b\n\r\f\u001b\u007f"
	for i := 0; i < 1536; i++ {
		var b strings.Builder
		b.WriteString(text)
		for j := 0; j <= i%100; j++ {
			x := rune(rng.IntN(utf8.MaxRune + 1))
			if j%2 == 0 {
				x %= 128
			}
			b.WriteRune(x)
		}
		var want bytes.Buffer
		enc := json.NewEncoder(&want)
		enc.SetEscapeHTML(false)
		if err := enc.Encode(b.String()); err != nil {
			t.Fatal(err)
		}
		if !bytes.Equal(append(quoted(nil, []byte(b.String())), '\n'), want.Bytes()) {
			t.Fatal(i)
		}
	}
}
func TestStreamAgainstReference(t *testing.T) {
	type named struct {
		File  string   `json:"file"`
		Terms []string `json:"terms"`
	}
	rng := rand.New(rand.NewPCG(10139, 731))
	for _, k := range []int{1, 8, 9, 10, 11, 63, 64, 65, 99, 100, 101, 127, 128, 129, 192, 255, 256, 257, 999, 1000, 1001, 1024, 4095, 4096} {
		for _, labels := range []bool{true, false} {
			names := make([]string, 17)
			words := make([][]byte, k)
			for i := range words {
				words[i] = []byte("snow\t\"❄&\u0000\u2028" + string(rune(i)))
			}
			raw := make([]uint64, len(names)*((k+63)/64))
			plain := make([][]int, len(names))
			pretty := make([]named, len(names))
			for i := range names {
				names[i] = "one\n🚏" + string(rune(i))
				plain[i] = []int{}
				pretty[i] = named{names[i], []string{}}
				for j := range words {
					if i%4 == 0 || i%4 > 1 && rng.IntN(5) > 1 {
						raw[i*((k+63)/64)+j/64] |= uint64(1) << (j % 64)
						plain[i] = append(plain[i], j+1)
						pretty[i].Terms = append(pretty[i].Terms, string(words[j]))
					}
				}
			}
			var want, got bytes.Buffer
			var target any = plain
			if labels {
				target = pretty
			}
			enc := json.NewEncoder(&want)
			enc.SetEscapeHTML(false)
			if err := enc.Encode(target); err != nil {
				t.Fatal(err)
			}
			if err := output(&got, names, words, raw, labels); err != nil || !bytes.Equal(got.Bytes(), want.Bytes()) {
				t.Fatal(k, labels, got.Len(), want.Len(), err)
			}
		}
	}
}
