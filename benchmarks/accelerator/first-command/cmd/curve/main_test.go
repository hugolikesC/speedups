package main

import (
	"bytes"
	"errors"
	"io"
	"speedups.local/first/curve"
	"strings"
	"testing"
)

type failed struct{}

func (failed) Read([]byte) (int, error)  { return 0, errors.New("read failed") }
func (failed) Write([]byte) (int, error) { return 0, errors.New("write failed") }

func TestStreams(t *testing.T) {
	const single = `[5,["*","x","x"]]`
	const pair = `[12,["if","<",0,1,-10,["*",2,"x"],25]]`
	line := single + strings.Repeat(" ", curve.MaxBytes-len(single))
	for _, item := range []struct {
		args     []string
		in, want string
		ok       bool
	}{
		{nil, single, "30\n", true},
		{[]string{"-"}, single + "\n", "30\n", true},
		{nil, line, "30\n", true},
		{nil, line + " ", "", false},
		{[]string{"--version"}, "", version + "\n", true},
		{[]string{"--batch"}, line + "\r\n" + pair + "\n", "30\n140\n", true},
		{[]string{"--batch", "-"}, single + "\n" + pair, "30\n140\n", true},
		{[]string{"--batch"}, "", "", false},
		{[]string{"--batch"}, single + "\n\n", "", false},
		{[]string{"--batch"}, single + "\n[0,1.1]", "", false},
		{[]string{"--batch"}, strings.Repeat(single+"\n", 128), strings.Repeat("30\n", 128), true},
		{[]string{"--batch"}, strings.Repeat(single+"\n", 129), "", false},
		{[]string{"--batch"}, single + "\n" + line + " ", "", false},
		{[]string{"a", "b"}, "", "", false},
	} {
		var out bytes.Buffer
		err := run(item.args, strings.NewReader(item.in), &out)
		if (err == nil) != item.ok || out.String() != item.want {
			t.Fatalf("%v %v %q", item.args, err, out.String())
		}
	}
	for _, batch := range []bool{false, true} {
		if process(failed{}, io.Discard, batch) == nil {
			t.Fatal("missed read failure")
		}
		if process(strings.NewReader(single), failed{}, batch) == nil {
			t.Fatal("missed write failure")
		}
	}
}
