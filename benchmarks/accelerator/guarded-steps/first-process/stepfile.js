#!/usr/bin/env node
"use strict";
// Portable command for systems with Node.js. Only local compiler sources
// are bundled into the function below. The rule file is passed as data.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function main(args) {
    if (args.length !== 3) throw Error("usage: node stepfile.js RULES SEED TICKS");
    const fd = fs.openSync(args[0],"r");
    const bytes = Buffer.alloc(131073);
    let used = 0;
    try {
        while (used < bytes.length) {
            const n = fs.readSync(fd,bytes,used,bytes.length-used,null);
            if (!n) break;
            used += n;
        }
    } finally {
        fs.closeSync(fd);
    }
    if (!used || used >= bytes.length || bytes.subarray(0,used).some(x=>!x || x>127)) {
        throw Error("expected 1 to 131072 bytes of ASCII without NUL");
    }
    const files = ["reader.js", "engine.js"];
    const js = files.map(k=>fs.readFileSync(path.join(__dirname,k),"utf8")).join("\n");
    const solve = vm.runInThisContext("(function(){\n'use strict';\n" + js +
                                      "\nreturn solveRuleFile;\n})()");
    console.log(solve(bytes.toString("ascii",0,used),args[1],args[2]));
}
try {
    main(process.argv.slice(2));
} catch (err) {
    console.error(err.message || "stepfile failed");
    process.exitCode = 1;
}
