// Parse the two rule definitions as data. No evaluation or external libraries.
// The consumer checks definite assignment, numeric types and terminal returns.

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Rules {
    pub initial: Rule,
    pub step: Rule,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Rule {
    pub params: Vec<String>,
    pub body: Vec<Stmt>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Stmt {
    Set(String, Expr),
    If(Expr, Vec<Stmt>, Vec<Stmt>),
    Return(Vec<Expr>),
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Expr {
    Int(String),
    Var(String),
    Neg(Box<Expr>),
    Not(Box<Expr>),
    If(Box<Expr>, Box<Expr>, Box<Expr>),
    Binary(String, Box<Expr>, Box<Expr>),
}

type Parsed<T> = Result<T, String>;

fn error(line: usize, reason: &str) -> String {
    format!("Rule line {line} ({reason})")
}

fn word(c: u8) -> bool {
    c.is_ascii_alphanumeric() || c == b'_'
}

fn header(s: &str) -> Option<usize> {
    let rest = s.strip_prefix("def")?;
    if !rest.starts_with([' ', '\t']) {
        return None;
    }
    let rest = rest.trim_start_matches([' ', '\t']);
    let n = rest.bytes().take_while(|&c| word(c)).count();
    match &rest[..n] {
        "initial" => Some(0),
        "step" => Some(1),
        _ => None,
    }
}

// Outside the selected definitions, skip descriptive text. Track only triple
// quotes across lines to keep example headers in documentation out of scope.
fn skip_text(s: &str, quote: &mut u8) {
    let bytes = s.as_bytes();
    let mut triple = *quote != 0;
    let mut i = 0;
    while i < bytes.len() {
        let c = bytes[i];
        if *quote != 0 {
            if c == b'\\' {
                i += 1;
            } else if c == *quote && (!triple || bytes[i..].starts_with(&[c; 3])) {
                if triple {
                    i += 2;
                }
                triple = false;
                *quote = 0;
            }
        } else if c == b'#' {
            break;
        } else if c == b'\'' || c == b'"' {
            *quote = c;
            triple = bytes[i..].starts_with(&[c; 3]);
            if triple {
                i += 2;
            }
        }
        i += 1;
    }
    if !triple {
        *quote = 0;
    }
}

struct Row<'s> {
    line: usize,
    level: usize,
    tokens: Vec<&'s str>,
    pos: usize,
    remaining: usize,
}

fn collect(source: &str) -> Parsed<[Vec<Row<'_>>; 2]> {
    let mut lines = source.split('\n').enumerate();
    let mut defs = [Vec::new(), Vec::new()];
    let mut active = None;
    let mut quote = 0;
    let mut budget = 32768;
    while let Some((index, mut s)) = lines.next() {
        let line = index + 1;
        if quote == 0 {
            let trim = s.trim_start_matches([' ', '\t']);
            if trim.is_empty() || trim.starts_with('#') {
                continue;
            }
            if trim.len() == s.len() {
                active = header(s);
                if let Some(id) = active {
                    if !defs[id].is_empty() {
                        return Err(error(line, "duplicate definition"));
                    }
                }
            }
        }
        let Some(id) = active else {
            skip_text(s, &mut quote);
            continue;
        };
        let spaces = s.bytes().take_while(|&c| c == b' ').count();
        if spaces % 4 != 0 {
            return Err(error(line, "expected groups of four spaces"));
        }
        let mut tokens = Vec::new();
        let mut depth = 0;
        loop {
            let mut rest = s.split_once('#').map_or(s, |(before, _)| before);
            loop {
                rest = rest.trim_start_matches(' ');
                let Some(&first) = rest.as_bytes().first() else {
                    break;
                };
                if budget == 0 {
                    return Err(error(line, "too many tokens"));
                }
                budget -= 1;
                // Every accepted token is ASCII, so its end is a UTF-8 boundary.
                let len = match first {
                    c if word(c) => rest.bytes().take_while(|&c| word(c)).count(),
                    b'/' if rest.starts_with("//") => 2 + usize::from(rest.starts_with("//=")),
                    b'+' | b'-' | b'*' | b'%' | b'<' | b'>' | b'!' | b'=' => {
                        1 + usize::from(rest.as_bytes().get(1) == Some(&b'='))
                    }
                    b'(' => {
                        if depth == 48 {
                            return Err(error(line, "too many parentheses"));
                        }
                        depth += 1;
                        1
                    }
                    b')' => {
                        if depth == 0 {
                            return Err(error(line, "unmatched parenthesis"));
                        }
                        depth -= 1;
                        1
                    }
                    b',' | b':' => 1,
                    _ => return Err(error(line, "unsupported character")),
                };
                let (token, tail) = rest.split_at(len);
                tokens.push(token);
                rest = tail;
            }
            if depth == 0 {
                break;
            }
            s = lines
                .next()
                .ok_or_else(|| error(line, "unclosed parenthesis"))?
                .1;
        }
        defs[id].push(Row {
            line,
            level: spaces / 4,
            tokens,
            pos: 0,
            remaining: 0,
        });
    }
    Ok(defs)
}

fn reserved(s: &str) -> bool {
    matches!(
        s,
        "False"
            | "None"
            | "True"
            | "and"
            | "as"
            | "assert"
            | "async"
            | "await"
            | "break"
            | "class"
            | "continue"
            | "def"
            | "del"
            | "elif"
            | "else"
            | "except"
            | "finally"
            | "for"
            | "from"
            | "global"
            | "if"
            | "import"
            | "in"
            | "is"
            | "lambda"
            | "nonlocal"
            | "not"
            | "or"
            | "pass"
            | "raise"
            | "return"
            | "try"
            | "while"
            | "with"
            | "yield"
            | "__debug__"
    )
}

impl<'s> Row<'s> {
    fn peek(&self) -> &'s str {
        self.tokens.get(self.pos).copied().unwrap_or("")
    }

    fn take(&mut self, token: &str) -> bool {
        if self.peek() == token {
            self.pos += 1;
            true
        } else {
            false
        }
    }

    fn expect(&mut self, token: &str) -> Parsed<()> {
        if !self.take(token) {
            return Err(error(self.line, &format!("expected {token}")));
        }
        Ok(())
    }

    fn finish(&self) -> Parsed<()> {
        if self.pos != self.tokens.len() {
            return Err(error(self.line, "unexpected trailing token"));
        }
        Ok(())
    }

    fn name(&mut self) -> Parsed<String> {
        let s = self.peek();
        if s.len() > 128
            || !matches!(s.as_bytes().first(), Some(b'a'..=b'z' | b'A'..=b'Z' | b'_'))
            || reserved(s)
        {
            return Err(error(self.line, "invalid or reserved name"));
        }
        self.pos += 1;
        Ok(s.to_owned())
    }

    fn number(&mut self) -> Parsed<Expr> {
        let s = self.peek();
        if s.len() > 511
            || (s.len() > 1 && s.starts_with('0'))
            || s.ends_with('_')
            || s.contains("__")
            || !s.bytes().all(|c| c.is_ascii_digit() || c == b'_')
        {
            return Err(error(self.line, "invalid decimal integer"));
        }
        let digits = if s.contains('_') {
            s.replace('_', "")
        } else {
            s.to_owned()
        };
        if digits.len() > 256 {
            return Err(error(self.line, "integer too long"));
        }
        self.pos += 1;
        Ok(Expr::Int(digits))
    }

    fn value(&mut self) -> Parsed<Expr> {
        self.remaining = 96;
        self.expression(1)
    }

    // Each operand, grouped expression or prefix operator consumes budget,
    // bounding left-associated trees as well as recursive descent.
    fn expression(&mut self, min: u8) -> Parsed<Expr> {
        if self.remaining == 0 {
            return Err(error(self.line, "expression too complex"));
        }
        self.remaining -= 1;
        let mut left = if self.take("(") {
            let group = self.expression(1)?;
            self.expect(")")?;
            group
        } else if self.take("-") {
            Expr::Neg(Box::new(self.expression(8)?))
        } else if min <= 4 && self.take("not") {
            Expr::Not(Box::new(self.expression(4)?))
        } else if self.peek().starts_with(|c: char| c.is_ascii_digit()) {
            self.number()?
        } else {
            Expr::Var(self.name()?)
        };
        let mut compared = false;
        loop {
            let op = self.peek();
            let power = match op {
                "if" => 1,
                "or" => 2,
                "and" => 3,
                "==" | "!=" | "<" | "<=" | ">" | ">=" => 5,
                "+" | "-" => 6,
                "*" | "//" | "%" => 7,
                _ => 0,
            };
            if power < min {
                return Ok(left);
            }
            self.pos += 1;
            if op == "if" {
                let test = self.expression(2)?;
                self.expect("else")?;
                left = Expr::If(
                    Box::new(test),
                    Box::new(left),
                    Box::new(self.expression(1)?),
                );
            } else {
                if power == 5 {
                    if compared {
                        return Err(error(self.line, "chained comparisons are unsupported"));
                    }
                    compared = true;
                }
                left = Expr::Binary(
                    op.to_owned(),
                    Box::new(left),
                    Box::new(self.expression(power + 1)?),
                );
            }
        }
    }

    // Distinguish a wrapped field list from a parenthesized first field.
    fn wrapped(&self) -> bool {
        if self.peek() != "(" || self.tokens.last() != Some(&")") {
            return false;
        }
        let mut depth = 0;
        for token in &self.tokens[self.pos + 1..self.tokens.len() - 1] {
            match *token {
                "(" => depth += 1,
                ")" if depth == 0 => return false,
                ")" => depth -= 1,
                _ => {}
            }
        }
        depth == 0
    }

    fn simple(&mut self, fields: usize) -> Parsed<Stmt> {
        if self.take("return") {
            while self.wrapped() {
                self.pos += 1;
                self.tokens.pop();
            }
            let mut values = Vec::with_capacity(fields);
            loop {
                if values.len() == fields {
                    return Err(error(self.line, "too many return fields"));
                }
                values.push(self.value()?);
                if !self.take(",") || self.peek().is_empty() {
                    break;
                }
            }
            self.finish()?;
            if values.len() != fields {
                return Err(error(self.line, "wrong return width"));
            }
            return Ok(Stmt::Return(values));
        }
        let name = self.name()?;
        let op = self.peek();
        if !matches!(op, "=" | "+=" | "-=" | "*=" | "//=" | "%=") {
            return Err(error(self.line, "expected assignment"));
        }
        self.pos += 1;
        let mut value = self.value()?;
        self.finish()?;
        if op != "=" {
            let binary = op[..op.len() - 1].to_owned();
            value = Expr::Binary(binary, Box::new(Expr::Var(name.clone())), Box::new(value));
        }
        Ok(Stmt::Set(name, value))
    }
}

struct Block<'s> {
    rows: std::iter::Peekable<std::vec::IntoIter<Row<'s>>>,
    fields: usize,
    returned: bool,
}

impl Block<'_> {
    fn suite(&mut self, level: usize, depth: usize, anchor: usize) -> Parsed<Vec<Stmt>> {
        let mut body = Vec::new();
        while let Some(mut row) = self.rows.next_if(|r| r.level >= level) {
            if row.level != level {
                return Err(error(row.line, "unexpected indentation"));
            }
            if row.take("if") {
                body.push(self.branch(row, depth)?);
            } else {
                let stmt = row.simple(self.fields)?;
                self.returned |= matches!(stmt, Stmt::Return(_));
                body.push(stmt);
            }
        }
        if body.is_empty() {
            return Err(error(anchor, "empty block"));
        }
        Ok(body)
    }

    fn branch(&mut self, mut row: Row<'_>, depth: usize) -> Parsed<Stmt> {
        if depth >= 32 {
            return Err(error(row.line, "too many nested branches"));
        }
        let test = row.value()?;
        row.expect(":")?;
        row.finish()?;
        let level = row.level;
        let yes = self.suite(level + 1, depth + 1, row.line)?;
        let no = if let Some(mut other) = self
            .rows
            .next_if(|r| r.level == level && r.peek() == "elif")
        {
            other.pos += 1;
            vec![self.branch(other, depth + 1)?]
        } else if let Some(mut other) = self
            .rows
            .next_if(|r| r.level == level && r.peek() == "else")
        {
            other.pos += 1;
            other.expect(":")?;
            other.finish()?;
            self.suite(level + 1, depth + 1, other.line)?
        } else {
            Vec::new()
        };
        Ok(Stmt::If(test, yes, no))
    }
}

fn definition(rows: Vec<Row<'_>>, kind: &str, expected: Option<usize>) -> Parsed<Rule> {
    let mut rows = rows.into_iter();
    let mut head = rows
        .next()
        .ok_or_else(|| error(1, "expected initial and step"))?;
    head.expect("def")?;
    head.expect(kind)?;
    head.expect("(")?;
    let mut params = Vec::new();
    while head.peek() != ")" {
        let name = head.name()?;
        if params.contains(&name) {
            return Err(error(head.line, "duplicate parameter"));
        }
        if params.len() == 16 {
            return Err(error(head.line, "too many fields"));
        }
        params.push(name);
        if !head.take(",") {
            break;
        }
    }
    head.expect(")")?;
    head.expect(":")?;
    head.finish()?;
    if params.is_empty() {
        return Err(error(head.line, "empty parameter list"));
    }
    if kind == "initial" && (params.len() != 1 || params[0] != "seed") {
        return Err(error(head.line, "expected initial(seed)"));
    }
    let mut block = Block {
        rows: rows.peekable(),
        fields: expected.unwrap_or(params.len()),
        returned: false,
    };
    let body = block.suite(1, 0, head.line)?;
    if let Some(extra) = block.rows.peek() {
        return Err(error(extra.line, "unexpected dedent"));
    }
    if !block.returned {
        return Err(error(head.line, "missing return"));
    }
    Ok(Rule { params, body })
}

/// Read 1 to 16 state fields. Match the JavaScript reader's size bound in
/// UTF-16 units, with four-space suites and parenthesized continuations.
pub fn read_rules(source: &str) -> Result<Rules, String> {
    const MAX_UNITS: usize = 262144;
    if source.len() > MAX_UNITS && source.encode_utf16().take(MAX_UNITS + 1).count() > MAX_UNITS {
        return Err(error(1, "invalid source size"));
    }
    let normalized;
    let source = if source.contains('\r') {
        normalized = source.replace("\r\n", "\n").replace('\r', "\n");
        &normalized
    } else {
        source
    };
    let [initial, step] = collect(source)?;
    let step = definition(step, "step", None)?;
    let initial = definition(initial, "initial", Some(step.params.len()))?;
    Ok(Rules { initial, step })
}
