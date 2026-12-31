package main

import (
	"bytes"
	"errors"
	"io"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const one = `["walk","",[[1,0],[7,-3],[[0,3],[1,1000000000000000]]]]`
const answer = "[[1,11],[1,2000000000000000]]\n"
const two = `["step","",[[10,0],[[[1,0,3],[1,1,3]],[[1,0,-1],[1,1,-1]]],3]]`
const three = `["sum","sum(i[0]*j[1] for i in rows for j in other if i[1]==j[0])",{"rows":[[2,3,1,0],[6,3,0,0]],"other":[[3,8,0,0]]}]`
const four = `["ranges","sum(i+j for i in range(n) for j in range(i+1))",{"n":4}]`

func TestLines(t *testing.T) {
	for input, want := range map[string]string{
		one: answer,
		one + "\r\n" + two + "\r\n" + three + "\n" + four + "\n": answer + "[15,40]\n64\n30\n",
		strings.Repeat(one+"\n", 128):                            strings.Repeat(answer, 128),
	} {
		path := filepath.Join(t.TempDir(), "jobs.jsonl")
		if err := os.WriteFile(path, []byte(input), 0600); err != nil {
			t.Fatal(err)
		}
		for _, name := range []string{"-", path} {
			var b bytes.Buffer
			if err := command([]string{name}, strings.NewReader(input), &b); err != nil || b.String() != want {
				t.Fatal(err, b.String())
			}
		}
	}
}

func TestInvalid(t *testing.T) {
	for _, input := range []string{"", "\n", "\n" + one, one + "\n\n", one + two, strings.Repeat(one+"\n", 129),
		one + "\n" + two + "\n" + `["walk","",[[0],[0],[[1,0]]]]`, two + "\n" + `["step",null,[[1],[[[1,1]]],1]]`,
		four + "\n" + `["walk","bad",[[0],[1],[]]]`, `["sum","x",{}]`, `["other","",[]]`, `[2,"",[]]`,
		`["ranges","sum(i for i in range(n))",{"n":1.5}]`, `["walk","",[[0],[0],[]],1]`, `["step","",null]`,
	} {
		var b bytes.Buffer
		if err := run(strings.NewReader(input), &b); err == nil || b.Len() != 0 {
			t.Fatal(input, b.String())
		}
	}
}

type fail struct{}

func (fail) Read(p []byte) (int, error)  { return 0, errors.New("failed read") }
func (fail) Write(p []byte) (int, error) { return 0, nil }
func TestIO(t *testing.T) {
	if run(fail{}, io.Discard) == nil || run(strings.NewReader(one), fail{}) != io.ErrShortWrite {
		t.Fatal("expected I/O error")
	}
	var w limited
	if _, err := w.Write(make([]byte, maxBytes+1)); err == nil || w.b.Len() != 0 {
		t.Fatal("output cap")
	}
	if run(io.LimitReader(zeroes{}, maxBytes+1), io.Discard) == nil {
		t.Fatal("input cap")
	}
}

type zeroes struct{}

func (zeroes) Read(p []byte) (int, error) { clear(p); return len(p), nil }
