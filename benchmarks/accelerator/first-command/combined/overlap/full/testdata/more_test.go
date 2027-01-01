package main

import (
	"bytes"
	"strings"
	"testing"
)

func TestGroupBoundaries(t *testing.T) {
	a := strings.Repeat(" ", 600) + one
	b := a[:100] + "\t" + a[101:]
	tests := []string{
		one + "\n" + one + "\n" + two + "\n" + three + "\n" + two + "\n" + one,
		one + "\r\n" + one + "\n" + one + "\r\n",
		one + "\n\n" + one, "bad\nbad\n", a + "\n" + b + "\n" + a + "\n" + b + "\n",
		strings.Repeat(one+"\n", 127) + "bad\n" + one, strings.Repeat(one+"\n", 129),
		strings.Repeat(one+"\n", 127) + "bad\nbad\n",
		strings.Repeat(one+"\n", 127) + "\n", strings.Repeat(a+"\n", 128),
	}
	for _, packet := range tests {
		var old, next bytes.Buffer
		e1 := original(strings.NewReader(packet), &old)
		e2 := run(strings.NewReader(packet), &next)
		if (e1 == nil) != (e2 == nil) || (e1 != nil && (e1.Error() != e2.Error() || next.Len() != 0)) || !bytes.Equal(old.Bytes(), next.Bytes()) {
			t.Fatal(e1, e2, old.Len(), next.Len())
		}
	}
}

func TestGroupBound(t *testing.T) {
	var w limited
	n, err := w.Write(bytes.Repeat([]byte("a"), maxBytes/2))
	if err != nil || n != maxBytes/2 {
		t.Fatal(err, n)
	}
	if err := replayLine(&w, 0, n); err != nil || w.b.Len() != maxBytes {
		t.Fatal(err)
	}
	if err := replayLine(&w, n, 2*n); err == nil || w.b.Len() != maxBytes || err.Error() != "results exceed 32 MiB" {
		t.Fatal(err, w.b.Len())
	}
}
