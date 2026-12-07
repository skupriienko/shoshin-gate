#![forbid(unsafe_code)]

use std::collections::{BTreeMap, BTreeSet};

use crate::json::JsonValue;

pub mod json {
    use std::collections::BTreeMap;

    #[derive(Debug, Clone, PartialEq)]
    pub enum JsonValue {
        Null,
        Bool(bool),
        Int(i64),
        Float(f64),
        Str(String),
        Array(Vec<JsonValue>),
        Object(BTreeMap<String, JsonValue>),
    }

    impl JsonValue {
        pub fn as_str(&self) -> Option<&str> {
            match self {
                JsonValue::Str(s) => Some(s.as_str()),
                _ => None,
            }
        }

        pub fn as_f64(&self) -> Option<f64> {
            match self {
                JsonValue::Float(f) => Some(*f),
                JsonValue::Int(i) => Some(*i as f64),
                _ => None,
            }
        }

        pub fn as_i64(&self) -> Option<i64> {
            match self {
                JsonValue::Int(i) => Some(*i),
                JsonValue::Float(f) if f.is_finite() && f.fract() == 0.0 => Some(*f as i64),
                _ => None,
            }
        }

        pub fn as_array(&self) -> Option<&[JsonValue]> {
            match self {
                JsonValue::Array(a) => Some(a.as_slice()),
                _ => None,
            }
        }

        pub fn as_object(&self) -> Option<&BTreeMap<String, JsonValue>> {
            match self {
                JsonValue::Object(m) => Some(m),
                _ => None,
            }
        }

        pub fn to_json_string(&self) -> String {
            let mut out = String::new();
            self.write_json(&mut out);
            out
        }

        fn write_json(&self, out: &mut String) {
            match self {
                JsonValue::Null => out.push_str("null"),
                JsonValue::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
                JsonValue::Int(i) => out.push_str(&format!("{i}")),
                JsonValue::Float(n) => {
                    if !n.is_finite() {
                        out.push_str("null");
                    } else if *n == 0.0 {
                        out.push_str("0.0");
                    } else {
                        let s = format!("{n}");
                        out.push_str(&s);
                        if !s.contains('.') && !s.contains('e') && !s.contains('E') {
                            out.push_str(".0");
                        }
                    }
                }
                JsonValue::Str(s) => write_escaped_str(s, out),
                JsonValue::Array(arr) => {
                    out.push('[');
                    for (i, item) in arr.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        item.write_json(out);
                    }
                    out.push(']');
                }
                JsonValue::Object(map) => {
                    out.push('{');
                    for (i, (k, v)) in map.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        write_escaped_str(k, out);
                        out.push(':');
                        v.write_json(out);
                    }
                    out.push('}');
                }
            }
        }
    }

    fn write_escaped_str(s: &str, out: &mut String) {
        out.push('"');
        for ch in s.chars() {
            match ch {
                '"' => out.push_str("\\\""),
                '\\' => out.push_str("\\\\"),
                '\n' => out.push_str("\\n"),
                '\r' => out.push_str("\\r"),
                '\t' => out.push_str("\\t"),
                c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
                c => out.push(c),
            }
        }
        out.push('"');
    }

    struct Parser<'a> {
        bytes: &'a [u8],
        pos: usize,
    }

    impl<'a> Parser<'a> {
        fn new(s: &'a str) -> Self {
            Self {
                bytes: s.as_bytes(),
                pos: 0,
            }
        }

        fn skip_ws(&mut self) {
            while self.pos < self.bytes.len() && self.bytes[self.pos].is_ascii_whitespace() {
                self.pos += 1;
            }
        }

        fn peek(&self) -> Option<u8> {
            self.bytes.get(self.pos).copied()
        }

        fn next(&mut self) -> Option<u8> {
            let b = self.peek()?;
            self.pos += 1;
            Some(b)
        }

        fn parse_value(&mut self) -> Result<JsonValue, String> {
            self.skip_ws();
            match self.peek() {
                Some(b'"') => self.parse_string().map(JsonValue::Str),
                Some(b'{') => self.parse_object(),
                Some(b'[') => self.parse_array(),
                Some(b't') => self.parse_literal(b"true", JsonValue::Bool(true)),
                Some(b'f') => self.parse_literal(b"false", JsonValue::Bool(false)),
                Some(b'n') => self.parse_literal(b"null", JsonValue::Null),
                Some(b'-') | Some(b'0'..=b'9') => self.parse_number(),
                Some(c) => Err(format!("Unexpected character '{}' at {}", c as char, self.pos)),
                None => Err("Unexpected end of JSON".to_string()),
            }
        }

        fn parse_literal(&mut self, lit: &[u8], val: JsonValue) -> Result<JsonValue, String> {
            if self.bytes[self.pos..].starts_with(lit) {
                self.pos += lit.len();
                Ok(val)
            } else {
                Err(format!("Invalid literal at {}", self.pos))
            }
        }

        fn parse_string(&mut self) -> Result<String, String> {
            if self.next() != Some(b'"') {
                return Err("Expected '\"'".to_string());
            }
            let mut out = String::new();
            while let Some(b) = self.next() {
                match b {
                    b'"' => return Ok(out),
                    b'\\' => match self.next() {
                        Some(b'"') => out.push('"'),
                        Some(b'\\') => out.push('\\'),
                        Some(b'/') => out.push('/'),
                        Some(b'b') => out.push('\u{0008}'),
                        Some(b'f') => out.push('\u{000c}'),
                        Some(b'n') => out.push('\n'),
                        Some(b'r') => out.push('\r'),
                        Some(b't') => out.push('\t'),
                        Some(b'u') => {
                            let hex = self.read_hex4()?;
                            if (0xD800..=0xDBFF).contains(&hex) {
                                if self.next() != Some(b'\\') || self.next() != Some(b'u') {
                                    return Err("Invalid UTF-16 surrogate pair".to_string());
                                }
                                let low = self.read_hex4()?;
                                let code = 0x10000
                                    + (((hex as u32 - 0xD800) << 10) | (low as u32 - 0xDC00));
                                let ch = char::from_u32(code).ok_or("Invalid codepoint")?;
                                out.push(ch);
                            } else {
                                let ch = char::from_u32(hex as u32).ok_or("Invalid codepoint")?;
                                out.push(ch);
                            }
                        }
                        _ => return Err("Invalid escape sequence".to_string()),
                    },
                    c if c < 0x80 => out.push(c as char),
                    _ => {
                        self.pos -= 1;
                        let rest = std::str::from_utf8(&self.bytes[self.pos..])
                            .map_err(|_| "Invalid UTF-8".to_string())?;
                        let ch = rest.chars().next().ok_or("EOF in string")?;
                        self.pos += ch.len_utf8();
                        out.push(ch);
                    }
                }
            }
            Err("Unterminated string".to_string())
        }

        fn read_hex4(&mut self) -> Result<u16, String> {
            let mut val: u16 = 0;
            for _ in 0..4 {
                let b = self.next().ok_or("Unexpected EOF in \\uXXXX")?;
                let d = match b {
                    b'0'..=b'9' => (b - b'0') as u16,
                    b'a'..=b'f' => (b - b'a' + 10) as u16,
                    b'A'..=b'F' => (b - b'A' + 10) as u16,
                    _ => return Err("Invalid hex digit".to_string()),
                };
                val = (val << 4) | d;
            }
            Ok(val)
        }

        fn parse_number(&mut self) -> Result<JsonValue, String> {
            let start = self.pos;
            if self.peek() == Some(b'-') {
                self.pos += 1;
            }
            let mut is_float = false;
            while matches!(self.peek(), Some(b'0'..=b'9')) {
                self.pos += 1;
            }
            if self.peek() == Some(b'.') {
                is_float = true;
                self.pos += 1;
                while matches!(self.peek(), Some(b'0'..=b'9')) {
                    self.pos += 1;
                }
            }
            if matches!(self.peek(), Some(b'e') | Some(b'E')) {
                is_float = true;
                self.pos += 1;
                if matches!(self.peek(), Some(b'+') | Some(b'-')) {
                    self.pos += 1;
                }
                while matches!(self.peek(), Some(b'0'..=b'9')) {
                    self.pos += 1;
                }
            }
            let s = std::str::from_utf8(&self.bytes[start..self.pos])
                .map_err(|_| "Invalid number".to_string())?;
            if is_float {
                let f: f64 = s.parse().map_err(|_| format!("Invalid float: {s}"))?;
                Ok(JsonValue::Float(f))
            } else {
                let i: i64 = s.parse().map_err(|_| format!("Invalid int: {s}"))?;
                Ok(JsonValue::Int(i))
            }
        }

        fn parse_array(&mut self) -> Result<JsonValue, String> {
            self.next();
            let mut arr = Vec::new();
            self.skip_ws();
            if self.peek() == Some(b']') {
                self.next();
                return Ok(JsonValue::Array(arr));
            }
            loop {
                arr.push(self.parse_value()?);
                self.skip_ws();
                match self.next() {
                    Some(b',') => continue,
                    Some(b']') => return Ok(JsonValue::Array(arr)),
                    _ => return Err("Expected ',' or ']' in array".to_string()),
                }
            }
        }

        fn parse_object(&mut self) -> Result<JsonValue, String> {
            self.next();
            let mut map = BTreeMap::new();
            self.skip_ws();
            if self.peek() == Some(b'}') {
                self.next();
                return Ok(JsonValue::Object(map));
            }
            loop {
                self.skip_ws();
                let key = self.parse_string()?;
                self.skip_ws();
                if self.next() != Some(b':') {
                    return Err("Expected ':' in object".to_string());
                }
                let val = self.parse_value()?;
                map.insert(key, val);
                self.skip_ws();
                match self.next() {
                    Some(b',') => continue,
                    Some(b'}') => return Ok(JsonValue::Object(map)),
                    _ => return Err("Expected ',' or '}' in object".to_string()),
                }
            }
        }
    }

    pub fn parse_json(s: &str) -> Result<JsonValue, String> {
        let mut p = Parser::new(s);
        let val = p.parse_value()?;
        p.skip_ws();
        if p.pos != p.bytes.len() {
            return Err("Trailing data after JSON value".to_string());
        }
        Ok(val)
    }
}

fn round4(v: f64) -> f64 {
    (v * 10000.0).round() / 10000.0
}

fn keyword_set() -> BTreeSet<&'static str> {
    [
        "def", "fn", "class", "struct", "if", "elif", "else", "for", "while", "return",
        "import", "from", "as", "with", "try", "except", "finally", "raise", "yield",
        "async", "await", "let", "mut", "pub", "use", "mod", "match", "impl", "trait",
        "enum", "const", "static", "true", "false", "True", "False", "None", "self",
        "cls", "int", "str", "float", "bool", "list", "dict", "set", "tuple", "len",
        "range", "print", "assert", "pass", "break", "continue", "in", "is", "not",
        "and", "or", "lambda", "del", "global", "nonlocal", "type", "super", "object",
        "Exception", "ValueError", "TypeError", "KeyError", "RuntimeError", "Path",
        "Any", "Option", "Result", "Some", "Ok", "Err", "Vec", "String",
    ]
    .into_iter()
    .collect()
}

fn strip_inline_comment(s: &str) -> (String, bool) {
    let chars: Vec<char> = s.chars().collect();
    let mut in_single = false;
    let mut in_double = false;
    let mut escaped = false;
    let mut i = 0;
    while i < chars.len() {
        let ch = chars[i];
        if escaped {
            escaped = false;
            i += 1;
            continue;
        }
        if (in_single || in_double) && ch == '\\' {
            escaped = true;
            i += 1;
            continue;
        }
        if ch == '\'' && !in_double {
            in_single = !in_single;
            i += 1;
            continue;
        }
        if ch == '"' && !in_single {
            in_double = !in_double;
            i += 1;
            continue;
        }
        if !in_single && !in_double {
            if ch == '#' || (ch == '/' && i + 1 < chars.len() && chars[i + 1] == '/') {
                let prefix: String = chars[..i].iter().collect();
                return (prefix.trim_end().to_string(), true);
            }
        }
        i += 1;
    }
    (s.to_string(), false)
}

fn normalize_code_line(
    line: &str,
    keywords: &BTreeSet<&'static str>,
    fn_map: &mut BTreeMap<String, String>,
    var_map: &mut BTreeMap<String, String>,
) -> String {
    let chars: Vec<char> = line.chars().collect();
    let mut out = String::new();
    let mut i = 0;
    let mut prev_word = String::new();
    let mut in_single = false;
    let mut in_double = false;
    let mut escaped = false;

    while i < chars.len() {
        let ch = chars[i];
        if in_single || in_double {
            out.push(ch);
            if escaped {
                escaped = false;
            } else if ch == '\\' {
                escaped = true;
            } else if (in_single && ch == '\'') || (in_double && ch == '"') {
                in_single = false;
                in_double = false;
            }
            i += 1;
            continue;
        }
        if ch == '\'' {
            in_single = true;
            out.push(ch);
            i += 1;
            continue;
        }
        if ch == '"' {
            in_double = true;
            out.push(ch);
            i += 1;
            continue;
        }
        if ch.is_ascii_alphabetic() || ch == '_' {
            let start = i;
            while i < chars.len() && (chars[i].is_ascii_alphanumeric() || chars[i] == '_') {
                i += 1;
            }
            let ident: String = chars[start..i].iter().collect();
            if keywords.contains(ident.as_str()) {
                out.push_str(&ident);
                prev_word = ident;
            } else if prev_word == "def" || prev_word == "fn" {
                let mapped = if let Some(existing) = fn_map.get(&ident) {
                    existing.clone()
                } else {
                    let next_name = format!("fn_{}", fn_map.len() + 1);
                    fn_map.insert(ident.clone(), next_name.clone());
                    next_name
                };
                out.push_str(&mapped);
                prev_word = ident;
            } else if let Some(existing_fn) = fn_map.get(&ident) {
                out.push_str(existing_fn);
                prev_word = ident;
            } else {
                let mapped = if let Some(existing) = var_map.get(&ident) {
                    existing.clone()
                } else {
                    let next_name = format!("var_{}", var_map.len() + 1);
                    var_map.insert(ident.clone(), next_name.clone());
                    next_name
                };
                out.push_str(&mapped);
                prev_word = ident;
            }
            continue;
        }
        if !ch.is_ascii_whitespace() {
            prev_word.clear();
        }
        out.push(ch);
        i += 1;
    }
    out
}

pub fn anonymize_solomon_diff(diff_text: &str) -> JsonValue {
    let keywords = keyword_set();
    let mut fn_map: BTreeMap<String, String> = BTreeMap::new();
    let mut var_map: BTreeMap<String, String> = BTreeMap::new();
    let mut stripped_metadata_count: i64 = 0;
    let mut stripped_comment_count: i64 = 0;
    let mut out_lines: Vec<String> = Vec::new();

    let meta_prefixes = [
        "author:",
        "from:",
        "date:",
        "signed-off-by:",
        "co-authored-by:",
        "reviewed-by:",
        "committed-by:",
        "commitdate:",
    ];

    if !diff_text.is_empty() {
        for raw_line in diff_text.split('\n') {
            let trimmed_lower = raw_line.trim_start().to_ascii_lowercase();
            if meta_prefixes.iter().any(|p| trimmed_lower.starts_with(p)) {
                stripped_metadata_count += 1;
                continue;
            }
            if raw_line.starts_with("diff --git ")
                || raw_line.starts_with("index ")
                || raw_line.starts_with("--- ")
                || raw_line.starts_with("+++ ")
                || raw_line.starts_with("@@ ")
            {
                out_lines.push(raw_line.to_string());
                continue;
            }
            if let Some(first) = raw_line.chars().next() {
                if first == '+' || first == '-' || first == ' ' {
                    let body = &raw_line[1..];
                    let (no_comment, had_comment) = strip_inline_comment(body);
                    if had_comment {
                        stripped_comment_count += 1;
                    }
                    let norm_body = normalize_code_line(&no_comment, &keywords, &mut fn_map, &mut var_map);
                    out_lines.push(format!("{first}{norm_body}"));
                    continue;
                }
            }
            let (no_comment, had_comment) = strip_inline_comment(raw_line);
            if had_comment {
                stripped_comment_count += 1;
            }
            out_lines.push(normalize_code_line(&no_comment, &keywords, &mut fn_map, &mut var_map));
        }
    }

    let mut obj = BTreeMap::new();
    obj.insert("anonymized_diff".to_string(), JsonValue::Str(out_lines.join("\n")));
    obj.insert("stripped_metadata_count".to_string(), JsonValue::Int(stripped_metadata_count));
    obj.insert("stripped_comment_count".to_string(), JsonValue::Int(stripped_comment_count));
    obj.insert("normalized_fn_count".to_string(), JsonValue::Int(fn_map.len() as i64));
    obj.insert("normalized_var_count".to_string(), JsonValue::Int(var_map.len() as i64));
    obj.insert(
        "identifier_map_size".to_string(),
        JsonValue::Int((fn_map.len() + var_map.len()) as i64),
    );
    JsonValue::Object(obj)
}

fn tokenize_words_and_symbols(line: &str) -> Vec<String> {
    let chars: Vec<char> = line.chars().collect();
    let mut tokens = Vec::new();
    let mut i = 0;
    let mut in_single = false;
    let mut in_double = false;
    let mut escaped = false;

    while i < chars.len() {
        let ch = chars[i];
        if in_single || in_double {
            if escaped {
                escaped = false;
            } else if ch == '\\' {
                escaped = true;
            } else if (in_single && ch == '\'') || (in_double && ch == '"') {
                in_single = false;
                in_double = false;
            }
            i += 1;
            continue;
        }
        if ch == '\'' {
            in_single = true;
            i += 1;
            continue;
        }
        if ch == '"' {
            in_double = true;
            i += 1;
            continue;
        }
        if ch.is_ascii_alphabetic() || ch == '_' {
            let start = i;
            while i < chars.len() && (chars[i].is_ascii_alphanumeric() || chars[i] == '_') {
                i += 1;
            }
            tokens.push(chars[start..i].iter().collect());
            continue;
        }
        if ch == '=' || ch == '!' || ch == '<' || ch == '>' || ch == '+' || ch == '-' || ch == '*' || ch == '/' || ch == ':' {
            if i + 1 < chars.len() && chars[i + 1] == '=' {
                tokens.push(chars[i..=i + 1].iter().collect());
                i += 2;
                continue;
            }
            tokens.push(ch.to_string());
            i += 1;
            continue;
        }
        if ch == '[' || ch == '{' {
            tokens.push(ch.to_string());
        }
        i += 1;
    }
    tokens
}

pub fn score_hyle_ast(source: &str, matter_weight: f64, form_weight: f64) -> JsonValue {
    let mut loc: i64 = 0;
    let mut matter_score: i64 = 0;
    let mut form_score: i64 = 0;
    let mut branch_count: i64 = 0;

    let form_only = ["def", "class", "with", "try", "finally", "match"];
    let branch_kw = ["if", "elif", "for", "while", "except", "case", "and", "or"];

    for raw_line in source.lines() {
        let trimmed = raw_line.trim();
        if trimmed.is_empty() || trimmed.starts_with('#') {
            continue;
        }
        loc += 1;
        let (code, _) = strip_inline_comment(trimmed);
        let tokens = tokenize_words_and_symbols(&code);
        let mut has_assign = false;
        for (idx, tok) in tokens.iter().enumerate() {
            if tok == "=" {
                has_assign = true;
            } else if tok == "[" || tok == "{" {
                matter_score += 1;
            } else if tok == ":" && idx > 0 && idx + 1 < tokens.len() && !trimmed.ends_with(':') {
                matter_score += 1;
            } else if form_only.contains(&tok.as_str()) {
                form_score += 1;
            } else if branch_kw.contains(&tok.as_str()) {
                form_score += 1;
                branch_count += 1;
            }
        }
        if has_assign {
            matter_score += 1;
        }
    }

    let cyclomatic_complexity = if loc == 0 { 0 } else { 1 + branch_count };
    let hyle_ratio = round4(matter_score as f64 / (form_score.max(1) as f64));
    let weighted_hyle_index = round4(matter_score as f64 * matter_weight + form_score as f64 * form_weight);
    let verdict = if loc == 0 {
        "empty"
    } else if hyle_ratio > 2.5 && cyclomatic_complexity > 10 {
        "critical_bloat"
    } else if hyle_ratio > 2.5 {
        "matter_bloat"
    } else if cyclomatic_complexity > 10 {
        "form_complex"
    } else {
        "balanced"
    };

    let mut obj = BTreeMap::new();
    obj.insert("loc".to_string(), JsonValue::Int(loc));
    obj.insert("matter_score".to_string(), JsonValue::Int(matter_score));
    obj.insert("form_score".to_string(), JsonValue::Int(form_score));
    obj.insert("cyclomatic_complexity".to_string(), JsonValue::Int(cyclomatic_complexity));
    obj.insert("hyle_ratio".to_string(), JsonValue::Float(hyle_ratio));
    obj.insert("weighted_hyle_index".to_string(), JsonValue::Float(weighted_hyle_index));
    obj.insert("verdict".to_string(), JsonValue::Str(verdict.to_string()));
    JsonValue::Object(obj)
}

pub fn check_entropy_gate(
    base_source: &str,
    head_source: &str,
    max_delta_cc: i64,
    max_delta_loc: i64,
    max_hyle_ratio: f64,
) -> JsonValue {
    let base = score_hyle_ast(base_source, 1.0, 1.5);
    let head = score_hyle_ast(head_source, 1.0, 1.5);
    let bm = base.as_object().unwrap();
    let hm = head.as_object().unwrap();

    let delta_loc = hm["loc"].as_i64().unwrap_or(0) - bm["loc"].as_i64().unwrap_or(0);
    let delta_cc = hm["cyclomatic_complexity"].as_i64().unwrap_or(0)
        - bm["cyclomatic_complexity"].as_i64().unwrap_or(0);
    let delta_matter = hm["matter_score"].as_i64().unwrap_or(0) - bm["matter_score"].as_i64().unwrap_or(0);
    let delta_form = hm["form_score"].as_i64().unwrap_or(0) - bm["form_score"].as_i64().unwrap_or(0);
    let head_hyle_ratio = hm["hyle_ratio"].as_f64().unwrap_or(0.0);

    let mut violations: Vec<JsonValue> = Vec::new();
    if delta_cc > max_delta_cc {
        violations.push(JsonValue::Str(format!(
            "delta_cc {delta_cc} exceeds max_delta_cc {max_delta_cc}"
        )));
    }
    if delta_loc > max_delta_loc {
        violations.push(JsonValue::Str(format!(
            "delta_loc {delta_loc} exceeds max_delta_loc {max_delta_loc}"
        )));
    }
    if head_hyle_ratio > max_hyle_ratio {
        violations.push(JsonValue::Str(format!(
            "head_hyle_ratio {head_hyle_ratio} exceeds max_hyle_ratio {max_hyle_ratio}"
        )));
    }

    let passed = violations.is_empty();
    let mut obj = BTreeMap::new();
    obj.insert("passed".to_string(), JsonValue::Bool(passed));
    obj.insert(
        "fire_filter_status".to_string(),
        JsonValue::Str(if passed { "PASS" } else { "BLOCK" }.to_string()),
    );
    obj.insert("delta_loc".to_string(), JsonValue::Int(delta_loc));
    obj.insert("delta_cc".to_string(), JsonValue::Int(delta_cc));
    obj.insert("delta_matter".to_string(), JsonValue::Int(delta_matter));
    obj.insert("delta_form".to_string(), JsonValue::Int(delta_form));
    obj.insert("head_hyle_ratio".to_string(), JsonValue::Float(head_hyle_ratio));
    obj.insert("violations".to_string(), JsonValue::Array(violations));
    JsonValue::Object(obj)
}

pub fn lint_rhetorical_commit(message: &str) -> JsonValue {
    let lines: Vec<&str> = message.lines().collect();
    let mut subject = String::new();
    let mut body_start = 0usize;
    for (idx, line) in lines.iter().enumerate() {
        let t = line.trim();
        if !t.is_empty() {
            subject = t.to_string();
            body_start = idx + 1;
            break;
        }
    }

    let mut current: Option<&str> = None;
    let mut sections: BTreeMap<&str, Vec<String>> = BTreeMap::new();
    for line in &lines[body_start..] {
        let trimmed = line.trim();
        let lower = trimmed.to_ascii_lowercase();
        if lower.starts_with("why:") {
            current = Some("WHY");
            let rest = trimmed[4..].trim();
            if !rest.is_empty() {
                sections.entry("WHY").or_default().push(rest.to_string());
            }
        } else if lower.starts_with("what:") {
            current = Some("WHAT");
            let rest = trimmed[5..].trim();
            if !rest.is_empty() {
                sections.entry("WHAT").or_default().push(rest.to_string());
            }
        } else if lower.starts_with("impact:") {
            current = Some("IMPACT");
            let rest = trimmed[7..].trim();
            if !rest.is_empty() {
                sections.entry("IMPACT").or_default().push(rest.to_string());
            }
        } else if let Some(sec) = current {
            if !trimmed.is_empty() {
                sections.entry(sec).or_default().push(trimmed.to_string());
            }
        }
    }

    let has_why = sections.get("WHY").map(|v| !v.is_empty()).unwrap_or(false);
    let has_what = sections.get("WHAT").map(|v| !v.is_empty()).unwrap_or(false);
    let has_impact = sections.get("IMPACT").map(|v| !v.is_empty()).unwrap_or(false);

    let mut missing_sections = Vec::new();
    if !has_why {
        missing_sections.push(JsonValue::Str("WHY".to_string()));
    }
    if !has_what {
        missing_sections.push(JsonValue::Str("WHAT".to_string()));
    }
    if !has_impact {
        missing_sections.push(JsonValue::Str("IMPACT".to_string()));
    }

    let subject_length = subject.chars().count() as i64;
    let mut warnings = Vec::new();
    if subject.is_empty() {
        warnings.push(JsonValue::Str("Empty commit subject".to_string()));
    } else if subject_length > 72 {
        warnings.push(JsonValue::Str("Subject exceeds 72 characters".to_string()));
    }

    let subject_pts = if subject.is_empty() {
        0
    } else if subject_length <= 72 {
        25
    } else {
        15
    };
    let score = subject_pts
        + if has_why { 25 } else { 0 }
        + if has_what { 25 } else { 0 }
        + if has_impact { 25 } else { 0 };
    let ok = !subject.is_empty() && has_why && has_what && has_impact;

    let mut obj = BTreeMap::new();
    obj.insert("ok".to_string(), JsonValue::Bool(ok));
    obj.insert("score".to_string(), JsonValue::Int(score));
    obj.insert("subject".to_string(), JsonValue::Str(subject));
    obj.insert("subject_length".to_string(), JsonValue::Int(subject_length));
    obj.insert("has_why".to_string(), JsonValue::Bool(has_why));
    obj.insert("has_what".to_string(), JsonValue::Bool(has_what));
    obj.insert("has_impact".to_string(), JsonValue::Bool(has_impact));
    obj.insert("missing_sections".to_string(), JsonValue::Array(missing_sections));
    obj.insert("warnings".to_string(), JsonValue::Array(warnings));
    JsonValue::Object(obj)
}

pub fn compile_historia_changelog(commits: &[JsonValue], version: &str) -> JsonValue {
    let mut buckets: BTreeMap<&str, Vec<String>> = BTreeMap::new();
    let order = ["Features", "Fixes", "Refactors", "Docs & Tests", "Other"];
    for k in order {
        buckets.insert(k, Vec::new());
    }

    let mut commit_count: i64 = 0;
    let mut compliant_count: i64 = 0;

    for item in commits {
        let Some(map) = item.as_object() else {
            continue;
        };
        let msg = map.get("message").and_then(|v| v.as_str()).unwrap_or("");
        let sha_raw = map.get("sha").and_then(|v| v.as_str()).unwrap_or("unknown");
        let short_sha: String = if sha_raw.is_empty() {
            "unknown".to_string()
        } else {
            sha_raw.chars().take(7).collect()
        };
        let lint = lint_rhetorical_commit(msg);
        let lm = lint.as_object().unwrap();
        let subject = lm["subject"].as_str().unwrap_or("");
        if subject.is_empty() {
            continue;
        }
        commit_count += 1;
        if matches!(lm["ok"], JsonValue::Bool(true)) {
            compliant_count += 1;
        }
        let lower = subject.to_ascii_lowercase();
        let cat = if lower.starts_with("feat") {
            "Features"
        } else if lower.starts_with("fix") {
            "Fixes"
        } else if lower.starts_with("refactor") || lower.starts_with("perf") {
            "Refactors"
        } else if lower.starts_with("docs") || lower.starts_with("test") {
            "Docs & Tests"
        } else {
            "Other"
        };
        buckets
            .get_mut(cat)
            .unwrap()
            .push(format!("- [{short_sha}] {subject}"));
    }

    let mut md_lines = vec![format!("# Changelog v{version}")];
    let mut sections_obj = BTreeMap::new();
    for cat in order {
        let items = &buckets[cat];
        sections_obj.insert(cat.to_string(), JsonValue::Int(items.len() as i64));
        if !items.is_empty() {
            md_lines.push(String::new());
            md_lines.push(format!("## {cat}"));
            for line in items {
                md_lines.push(line.clone());
            }
        }
    }

    let compliance_rate = if commit_count == 0 {
        1.0
    } else {
        round4(compliant_count as f64 / commit_count as f64)
    };

    let mut obj = BTreeMap::new();
    obj.insert("version".to_string(), JsonValue::Str(version.to_string()));
    obj.insert("commit_count".to_string(), JsonValue::Int(commit_count));
    obj.insert("compliant_count".to_string(), JsonValue::Int(compliant_count));
    obj.insert("compliance_rate".to_string(), JsonValue::Float(compliance_rate));
    obj.insert("sections".to_string(), JsonValue::Object(sections_obj));
    obj.insert("markdown".to_string(), JsonValue::Str(md_lines.join("\n")));
    JsonValue::Object(obj)
}

pub fn ok_response(result: JsonValue) -> JsonValue {
    let mut m = BTreeMap::new();
    m.insert("ok".to_string(), JsonValue::Bool(true));
    m.insert("result".to_string(), result);
    JsonValue::Object(m)
}

pub fn err_response(msg: &str) -> JsonValue {
    let mut m = BTreeMap::new();
    m.insert("ok".to_string(), JsonValue::Bool(false));
    m.insert("error".to_string(), JsonValue::Str(msg.to_string()));
    JsonValue::Object(m)
}

pub fn dispatch_request(req: &JsonValue) -> JsonValue {
    let Some(map) = req.as_object() else {
        return err_response("Request must be a JSON object");
    };
    let op = map.get("op").and_then(|v| v.as_str()).unwrap_or("");
    let payload = map.get("payload").and_then(|v| v.as_object());

    match op {
        "ping" => {
            let mut res = BTreeMap::new();
            res.insert("worker".to_string(), JsonValue::Str("shoshin-pr-worker".to_string()));
            res.insert("version".to_string(), JsonValue::Str(env!("CARGO_PKG_VERSION").to_string()));
            res.insert("forbid_unsafe".to_string(), JsonValue::Bool(true));
            ok_response(JsonValue::Object(res))
        }
        "anonymize_solomon_diff" => {
            let diff_text = payload
                .and_then(|p| p.get("diff_text"))
                .and_then(|v| v.as_str())
                .unwrap_or("");
            ok_response(anonymize_solomon_diff(diff_text))
        }
        "score_hyle_ast" => {
            let source = payload
                .and_then(|p| p.get("source"))
                .and_then(|v| v.as_str())
                .unwrap_or("");
            let mw = payload
                .and_then(|p| p.get("matter_weight"))
                .and_then(|v| v.as_f64())
                .unwrap_or(1.0);
            let fw = payload
                .and_then(|p| p.get("form_weight"))
                .and_then(|v| v.as_f64())
                .unwrap_or(1.5);
            ok_response(score_hyle_ast(source, mw, fw))
        }
        "check_entropy_gate" => {
            let base = payload
                .and_then(|p| p.get("base_source"))
                .and_then(|v| v.as_str())
                .unwrap_or("");
            let head = payload
                .and_then(|p| p.get("head_source"))
                .and_then(|v| v.as_str())
                .unwrap_or("");
            let max_cc = payload
                .and_then(|p| p.get("max_delta_cc"))
                .and_then(|v| v.as_i64())
                .unwrap_or(5);
            let max_loc = payload
                .and_then(|p| p.get("max_delta_loc"))
                .and_then(|v| v.as_i64())
                .unwrap_or(80);
            let max_ratio = payload
                .and_then(|p| p.get("max_hyle_ratio"))
                .and_then(|v| v.as_f64())
                .unwrap_or(3.0);
            ok_response(check_entropy_gate(base, head, max_cc, max_loc, max_ratio))
        }
        "lint_rhetorical_commit" => {
            let msg = payload
                .and_then(|p| p.get("message"))
                .and_then(|v| v.as_str())
                .unwrap_or("");
            ok_response(lint_rhetorical_commit(msg))
        }
        "compile_historia_changelog" => {
            let commits = payload
                .and_then(|p| p.get("commits"))
                .and_then(|v| v.as_array())
                .unwrap_or(&[]);
            let version = payload
                .and_then(|p| p.get("version"))
                .and_then(|v| v.as_str())
                .unwrap_or("1.0.0");
            ok_response(compile_historia_changelog(commits, version))
        }
        _ => err_response(&format!("Unknown op '{op}'")),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_solomon_anonymizer() {
        let diff = "Author: Jane Doe <jane@example.com>\n+def compute_tax(income):\n+    # secret comment\n+    rate = 0.2\n+    return income * rate";
        let res = anonymize_solomon_diff(diff);
        let obj = res.as_object().unwrap();
        let anon = obj["anonymized_diff"].as_str().unwrap();
        assert!(!anon.contains("Jane"));
        assert!(!anon.contains("secret comment"));
        assert!(anon.contains("fn_1"));
        assert!(anon.contains("var_1"));
    }

    #[test]
    fn test_hyle_and_entropy_gate() {
        let base = "def f(x):\n    return x + 1\n";
        let head = "def f(x):\n    if x > 0:\n        return x + 1\n    return 0\n";
        let gate = check_entropy_gate(base, head, 5, 80, 3.0);
        let obj = gate.as_object().unwrap();
        assert_eq!(obj["passed"], JsonValue::Bool(true));
        assert_eq!(obj["delta_cc"].as_i64(), Some(1));
    }

    #[test]
    fn test_rhetorical_commit_and_historia() {
        let msg = "feat: add gate\n\nWHY: Prevent drift\nWHAT: Add entropy check\nIMPACT: Safer PR merges";
        let lint = lint_rhetorical_commit(msg);
        assert_eq!(lint.as_object().unwrap()["ok"], JsonValue::Bool(true));

        let mut c = BTreeMap::new();
        c.insert("sha".to_string(), JsonValue::Str("abcdef123456".to_string()));
        c.insert("message".to_string(), JsonValue::Str(msg.to_string()));
        let ch = compile_historia_changelog(&[JsonValue::Object(c)], "1.0.0");
        assert!(ch.as_object().unwrap()["markdown"]
            .as_str()
            .unwrap()
            .contains("## Features"));
    }
}
