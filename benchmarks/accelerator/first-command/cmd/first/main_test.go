package main

import (
	"bytes"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestCommands(t *testing.T) {
	for _, sample := range []struct {
		args        []string
		input, want string
	}{
		{[]string{"sum", "sum(x[0]*y[1] for x in a for y in b if x[1]==y[0])"}, `{"a":[[2,3,0,0],[5,3,0,0],[7,1,0,0]],"b":[[3,9,0,0],[3,-1,0,0]]}`, "56"},
		{[]string{"ranges", "sum(i+j for i in range(n) for j in range(i+1))"}, `{"n":4}`, "30"},
		{[]string{"step"}, `[[10,0],[[[1,0,3],[1,1,3]],[[1,0,-1],[1,1,-1]]],3]`, "[15,40]"},
		{[]string{"walk"}, `[[1,2,1],[7,-2,5],[[0,0],[0,7],[2,1000000000000000]]]`, "[[0,0],[1,16],[2,1500000000000000]]"},
	} {
		file := filepath.Join(t.TempDir(), "input.json")
		if err := os.WriteFile(file, []byte(sample.input), 0600); err != nil {
			t.Fatal(err)
		}
		for _, path := range []string{"-", file} {
			var b bytes.Buffer
			if err := run(append(sample.args, path), strings.NewReader(sample.input), &b); err != nil || b.String() != sample.want+"\n" {
				t.Fatal(sample.args, err, b.String())
			}
		}
	}
}

func TestRejected(t *testing.T) {
	for _, args := range [][]string{nil, {"--version", "x"}, {"bad"}, {"sum", "-"}, {"ranges", "sum(i for i in range(n))", "-"}, {"walk", "-"}, {"step", "-"}, {"walk", "-", "-"}, {"sum", "__import__('os')", "-"}} {
		var b bytes.Buffer
		if run(args, strings.NewReader("[]"), &b) == nil || b.Len() != 0 {
			t.Fatal(args, b.String())
		}
	}
}

func TestHelp(t *testing.T) {
	for _, s := range []string{"--help", "-h", "--version"} {
		var out bytes.Buffer
		if run([]string{s}, nil, &out) != nil || !strings.HasPrefix(out.String(), "Speedups First 1.0.0") {
			t.Fatal(s)
		}
	}
}
