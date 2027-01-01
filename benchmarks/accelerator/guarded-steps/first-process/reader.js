/* Read two column-zero definitions from descriptive text. No source execution.
   Supply initial(seed) and step with 1 to 16 distinct ASCII parameters.
   Each return lists one expression per field. Decimal literals allow single
   underscores between digits and exclude leading zeros. Use four spaces per
   block, parentheses for continuations and # for comments. Each compound
   header occupies a logical line of its own. The consumer checks definite
   assignment, types and terminal return placement.

   Bounds are 262144 UTF-16 units, 32768 rule tokens, 48 open parentheses,
   32 branch levels including elif, 96 operands or subexpressions per value,
   128 characters per name and 256 digits per integer. */
function readRules(source) {
    "use strict";
    let line = 1;
    function fail(reason) {
        throw new Error("Rule line " + line + " (" + reason + ")");
    }
    if (typeof source !== "string" || source.length > 262144) fail("invalid source size");

    const reserved = new Set((
        "False None True and as assert async await break class continue def del elif else " +
        "except finally for from global if import in is lambda nonlocal not or pass raise " +
        "return try while with yield __debug__"
    ).split(" "));
    const prec = new Map([
        ["if", 1], ["or", 2], ["and", 3],
        ["==", 5], ["!=", 5], ["<", 5], ["<=", 5], [">", 5], [">=", 5],
        ["+", 6], ["-", 6], ["*", 7], ["//", 7], ["%", 7]
    ]);

    // Outside the two definitions, ignore even ill-formed code. Skip apparent
    // headers inside ordinary triple-quoted documentation as well.
    let quote = "";
    function skipText(s) {
        for (let j = 0; j < s.length;) {
            const ch = s[j++];
            if (quote) {
                if (ch === "\\") ++j;
                else if (s.startsWith(quote, j - 1)) {
                    j += quote.length - 1;
                    quote = "";
                }
            } else if (ch === "#") break;
            else if (ch === "'" || ch === '"') {
                quote = s.startsWith(ch + ch + ch, j - 1) ? ch + ch + ch : ch;
                j += quote.length - 1;
            }
        }
        if (quote.length === 1) quote = "";
    }

    const lines = source.split(/\r\n?|\n/);
    const defs = {initial: null, step: null};
    let active = null, budget = 32768;
    for (let i = 0; i < lines.length;) {
        line = i + 1;
        const s = lines[i];
        if (!quote && /^[ \t]*(?:#|$)/.test(s)) { ++i; continue; }
        if (!quote && !/^[ \t]/.test(s)) {
            const m = /^def[ \t]+(initial|step)\b/.exec(s);
            if (m && defs[m[1]]) fail("duplicate " + m[1]);
            active = m ? (defs[m[1]] = []) : null;
        }
        if (!active) { skipText(s); ++i; continue; }

        const spaces = /^ */.exec(s)[0].length;
        if (spaces % 4) fail("expected groups of four spaces");
        const words = [], opens = [], close = [];
        do {
            if (i === lines.length) fail("unclosed parenthesis");
            const text = lines[i++].split("#", 1)[0];
            // Catch every other non-space character as a token, so malformed
            // input cannot disappear in the gaps between recognized words.
            const parts = text.match(/\w+|\/\/=?|[+*%<>=!-]=?|[^ ]/g) || [];
            for (const token of parts) {
                if (--budget < 0) fail("too many tokens");
                if (token === "(") {
                    if (opens.length >= 48) fail("too many parentheses");
                    opens.push(words.length);
                } else if (token === ")") {
                    if (!opens.length) fail("unmatched parenthesis");
                    close[opens.pop()] = words.length;
                }
                words.push(token);
            }
        } while (opens.length);
        active.push({line, level: spaces / 4, words, close});
    }
    if (!defs.initial || !defs.step) fail("expected initial and step");

    let words, close, pos, end, remaining;
    function open(row) {
        line = row.line;
        words = row.words;
        close = row.close;
        pos = 0;
        end = words.length;
    }
    function peek() { return pos < end ? words[pos] : ""; }
    function take(s) {
        if (peek() !== s) return false;
        ++pos;
        return true;
    }
    function expect(s) { if (!take(s)) fail("expected " + s); }
    function finish() { if (pos !== end) fail("unexpected trailing token"); }
    function name() {
        const s = peek();
        if (s.length > 128 || !/^[A-Za-z_]\w*$/.test(s) || reserved.has(s))
            fail("invalid or reserved name");
        ++pos;
        return s;
    }

    // Precedence climbing. Prefix "not" binds below comparisons. Only a
    // conditional's false branch admits another unparenthesized conditional.
    function expression(min) {
        if (--remaining < 0) fail("expression too complex");
        let left;
        if (take("(")) {
            left = expression(1);
            expect(")");
        } else if (take("-")) left = ["neg", expression(8)];
        else if (min <= 4 && take("not")) left = ["not", expression(4)];
        else if (/^\d/.test(peek())) {
            const s = words[pos++];
            if (s.length > 511 || !/^(?:0|[1-9](?:_?\d)*)$/.test(s))
                fail("invalid decimal integer");
            const digits = s.replace(/_/g, "");
            if (digits.length > 256) fail("integer too long");
            left = ["int", digits];
        } else left = ["var", name()];

        let compared = false;
        while (true) {
            const op = peek(), power = prec.get(op);
            if (!power || power < min) return left;
            ++pos;
            if (op === "if") {
                const test = expression(2);
                expect("else");
                left = ["if", test, left, expression(1)];
            } else {
                if (power === 5) {
                    if (compared) fail("chained comparisons are unsupported");
                    compared = true;
                }
                left = [op, left, expression(power + 1)];
            }
        }
    }
    function value() {
        remaining = 96;
        return expression(1);
    }

    let fields;
    function definition(kind) {
        const rows = defs[kind], params = [];
        let next = 1, returns = 0;
        open(rows[0]);
        expect("def");
        expect(kind);
        expect("(");
        while (peek() !== ")") {
            const param = name();
            if (params.includes(param)) fail("duplicate parameter");
            if (params.length === 16) fail("too many fields");
            params.push(param);
            if (!take(",")) break;
        }
        expect(")");
        expect(":");
        finish();
        if (!params.length) fail("empty parameter list");
        if (kind === "step") fields = params.length;
        else if (params.length !== 1 || params[0] !== "seed") fail("expected initial(seed)");

        function simple() {
            if (take("return")) {
                // Only strip parentheses enclosing the entire field list.
                while (peek() === "(" && close[pos] === end - 1) { ++pos; --end; }
                const result = [];
                do {
                    if (result.length === fields) fail("too many return fields");
                    result.push(value());
                } while (take(",") && pos < end);
                finish();
                if (result.length !== fields) fail("wrong return width");
                ++returns;
                return ["return", result];
            }
            const target = name(), op = peek();
            if (!["=", "+=", "-=", "*=", "//=", "%="].includes(op))
                fail("expected assignment");
            ++pos;
            const rhs = value();
            finish();
            return ["set", target, op === "=" ? rhs : [op.slice(0, -1), ["var", target], rhs]];
        }
        function at(level, token) {
            return next < rows.length && rows[next].level === level &&
                   rows[next].words[0] === token;
        }
        function branch(level, depth) {
            if (depth >= 32) fail("too many nested branches");
            open(rows[next++]);
            ++pos; // if or elif
            const test = value();
            expect(":");
            finish();
            const yes = suite(level + 1, depth + 1);
            let no = [];
            if (at(level, "elif")) no = [branch(level, depth + 1)];
            else if (at(level, "else")) {
                open(rows[next++]);
                expect("else");
                expect(":");
                finish();
                no = suite(level + 1, depth + 1);
            }
            return ["if", test, yes, no];
        }
        function suite(level, depth) {
            const body = [];
            while (next < rows.length && rows[next].level >= level) {
                if (rows[next].level !== level) {
                    line = rows[next].line;
                    fail("unexpected indentation");
                }
                if (at(level, "if")) body.push(branch(level, depth));
                else {
                    open(rows[next++]);
                    body.push(simple());
                }
            }
            if (!body.length) fail("empty block");
            return body;
        }

        const body = suite(1, 0);
        if (next !== rows.length) { line = rows[next].line; fail("unexpected dedent"); }
        if (!returns) fail("missing return");
        return {params, body};
    }

    const step = definition("step");
    return {initial: definition("initial"), step};
}
