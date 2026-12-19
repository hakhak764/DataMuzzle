//! Prototype Rust port of the rules-only PII filter in `gateway/pii.py` (normalise, secrets, number
//! patterns, encoded blobs, names/places). Every pattern, word list and Unicode table is read from
//! `rules.json`, which `rust/export_rules.py` exports from the Python code, so the two cannot drift
//! silently. Offsets are character offsets in the original text, exactly like the Python `Entity`.
//!
//! Not ported (they are optional layers in Python): client term lists, the learned tagger, the local
//! LLM layer and Presidio. This crate is a measurement prototype, not a replacement.

use fancy_regex::Regex;
use serde_json::Value;
use std::cell::Cell;
use std::collections::HashSet;
use std::sync::OnceLock;
use unicode_normalization::UnicodeNormalization;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Entity {
    pub etype: &'static str,
    pub start: usize,
    pub end: usize,
}

thread_local! {
    // a regex hit the backtracking limit: the caller gets an UNVERIFIED entity (fail closed), never a silent miss
    static FAILED: Cell<bool> = const { Cell::new(false) };
}

// ------------------------------------------------------------------------------------------------
// rules.json
// ------------------------------------------------------------------------------------------------
struct Tables {
    cf: Vec<(u32, u32)>,
    printable: Vec<(u32, u32)>,
    space: Vec<(u32, u32)>,
    decimal: Vec<(u32, u8)>,
}

struct Names {
    first_ar: HashSet<String>,
    first_lat: HashSet<String>,
    ambig_ar: HashSet<String>,
    surnames_lat: HashSet<String>,
    surnames_ar: HashSet<String>,
    tn_places_ar: HashSet<String>,
    tn_places_lat: HashSet<String>,
    cities_ar: HashSet<String>,
    cities_lat: HashSet<String>,
    stop_ar: HashSet<String>,
    not_name_lat: HashSet<String>,
    brands_lat: HashSet<String>,
    not_place_ar: HashSet<String>,
    tagger_ignore: HashSet<String>,
    ar_word: Regex,
    ar_title_full: Regex,
    lat_title: Regex,
    lat_first: Regex,
    lat_tail: Regex,
    ar_loc: Regex,
    lat_loc: Regex,
    lat_word: Regex,
    expl_ar: Regex,
    kin_ar: Regex,
    cue_lat_i: Regex,
    cue_lat_s: Regex,
    ben: Regex,
    place_lat: Regex,
    place_ar: Regex,
    l1: Regex,
    l2: Regex,
    l3_strong: Regex,
    l3_weak: Regex,
    l3b: Regex,
    english: Regex,
    l5: Regex,
    a1: Regex,
    a2: Regex,
    a3: Regex,
    call: Regex,
}

struct Rules {
    t: Tables,
    strip: HashSet<char>,
    spaced: Regex,
    lookalike: Regex,
    patterns: Vec<(&'static str, Regex)>,
    b64: Regex,
    hex: Regex,
    pct: Regex,
    pem: Regex,
    tokens: Vec<Regex>,
    url_cred: Regex,
    label: Regex,
    label_filler: Regex,
    flag: Regex,
    placeholder: Regex,
    entropy_cand: Regex,
    n: Names,
}

fn ranges(v: &Value) -> Vec<(u32, u32)> {
    v.as_array().unwrap().iter().map(|r| (r[0].as_u64().unwrap() as u32, r[1].as_u64().unwrap() as u32)).collect()
}

fn in_ranges(r: &[(u32, u32)], c: char) -> bool {
    let c = c as u32;
    match r.binary_search_by(|&(a, b)| if b < c { std::cmp::Ordering::Less } else if a > c { std::cmp::Ordering::Greater } else { std::cmp::Ordering::Equal }) {
        Ok(_) => true,
        Err(_) => false,
    }
}

fn strs(v: &Value) -> HashSet<String> {
    v.as_array().unwrap().iter().map(|x| x.as_str().unwrap().to_string()).collect()
}

fn s(v: &Value) -> &str {
    v.as_str().unwrap()
}

/// Python `re` -> fancy-regex: Python's `\s` is `str.isspace()` (one class, built from Python's own table),
/// and Python's `$` (no MULTILINE) also matches before a final newline.
fn translate(p: &str, space_body: &str) -> String {
    let mut out = String::with_capacity(p.len() + 16);
    let mut it = p.chars().peekable();
    let mut in_class = false;
    let mut class_start = false;
    while let Some(c) = it.next() {
        match c {
            '\\' => {
                let n = it.next().unwrap_or('\\');
                if n == 's' {
                    if in_class { out.push_str(space_body) } else { out.push('['); out.push_str(space_body); out.push(']') }
                } else {
                    out.push('\\');
                    out.push(n);
                }
                class_start = false;
                continue;
            }
            '[' if !in_class => {
                in_class = true;
                class_start = true;
                out.push('[');
                if it.peek() == Some(&'^') {
                    out.push(it.next().unwrap());
                }
                continue;
            }
            ']' if in_class && !class_start => in_class = false,
            ']' if !in_class => {
                out.push_str("\\]");
                continue;
            }
            '$' if !in_class => {
                out.push_str("(?=\\n?\\z)");
                continue;
            }
            '-' | '&' | '~' if in_class => {
                // Rust treats "--", "&&", "~~" inside a class as set operations; Python treats them literally
                if it.peek() == Some(&c) {
                    out.push('\\');
                }
            }
            _ => {}
        }
        class_start = false;
        out.push(c);
    }
    out
}

fn space_body(sp: &[(u32, u32)]) -> String {
    sp.iter().map(|&(a, b)| format!("\\x{{{:X}}}-\\x{{{:X}}}", a, b)).collect()
}

fn compile_raw(p: &str, sb: &str, ic: bool, dotall: bool) -> Regex {
    let mut flags = String::new();
    if ic { flags.push('i'); }
    if dotall { flags.push('s'); }
    let body = translate(p, sb);
    let full = if flags.is_empty() { body } else { format!("(?{}){}", flags, body) };
    fancy_regex::RegexBuilder::new(&full)
        .backtrack_limit(1_000_000)
        .build()
        .unwrap_or_else(|e| panic!("cannot compile {:?}: {}", full, e))
}

fn compile_json(v: &Value, sb: &str) -> Regex {
    compile_raw(s(&v["pattern"]), sb, v["ignorecase"].as_bool().unwrap(), v["dotall"].as_bool().unwrap())
}

fn leak(s: &str) -> &'static str {
    Box::leak(s.to_string().into_boxed_str())
}

fn rules() -> &'static Rules {
    static R: OnceLock<Rules> = OnceLock::new();
    R.get_or_init(|| {
        let j: Value = serde_json::from_str(include_str!("../rules.json")).expect("rules.json");
        let tb = &j["tables"];
        let t = Tables {
            cf: ranges(&tb["cf"]),
            printable: ranges(&tb["printable"]),
            space: ranges(&tb["space"]),
            decimal: tb["decimal"].as_array().unwrap().iter().map(|r| (r[0].as_u64().unwrap() as u32, r[1].as_u64().unwrap() as u8)).collect(),
        };
        let sb = space_body(&t.space);
        let c = |v: &Value| compile_json(v, &sb);
        let r = |p: &str| compile_raw(p, &sb, false, false);
        let ri = |p: &str| compile_raw(p, &sb, true, false);
        let nj = &j["names"];
        let re = &nj["re"];
        let g = |k: &str| s(&re[k]).to_string();
        let (ar_titles, lat_titles, part, ar_loc_cues, lat_loc_cues, ar_word, lat_cap) =
            (g("AR_TITLES"), g("LAT_TITLES"), g("LAT_PARTICLES"), g("AR_LOC_CUES"), g("LAT_LOC_CUES"), g("AR_WORD"), g("LAT_CAP"));
        // AR_WORD[1:-1] exactly as names.py builds it (see docs/23: this "ال + word" branch can never match)
        let aw: Vec<char> = ar_word.chars().collect();
        let al_word = format!("ال{}+", aw[1..aw.len() - 1].iter().collect::<String>());
        let name = format!(r"{lat_cap}(?:\s+(?:{part}\s+)?{lat_cap}){{0,2}}");
        let esc = |v: &Value| v.as_array().unwrap().iter().map(|x| fancy_regex::escape(s(x)).into_owned()).collect::<Vec<_>>().join("|");
        let n = Names {
            first_ar: strs(&nj["first_ar"]),
            first_lat: strs(&nj["first_lat"]),
            ambig_ar: strs(&nj["ambig_ar"]),
            surnames_lat: strs(&nj["surnames_lat"]),
            surnames_ar: strs(&nj["surnames_ar"]),
            tn_places_ar: strs(&nj["tn_places_ar"]),
            tn_places_lat: strs(&nj["tn_places_lat"]),
            cities_ar: strs(&nj["cities_ar"]),
            cities_lat: strs(&nj["cities_lat"]),
            stop_ar: strs(&nj["stop_ar"]),
            not_name_lat: strs(&nj["not_name_lat"]),
            brands_lat: strs(&nj["brands_lat"]),
            not_place_ar: strs(&nj["not_place_ar"]),
            tagger_ignore: strs(&nj["tagger_ignore"]),
            ar_word: r(&ar_word),
            ar_title_full: r(&format!(r"\A(?:{ar_titles})\z")),
            lat_title: r(&format!(r"\b{lat_titles}\s+({lat_cap}(?:\s+(?:{part}\s+)?{lat_cap}){{0,2}})")),
            lat_first: r(r"\b([A-Za-z][a-zà-ÿ]+)\b"),
            lat_tail: r(&format!(r"\A(?:\s+(?:{part}\s+)?{lat_cap}){{0,2}}")),
            ar_loc: r(&format!(r"{ar_loc_cues}(?:\s+(?:{ar_word}|\d+)){{1,3}}(?:\s*،\s*{ar_word})?")),
            lat_loc: ri(&format!(r"(?:\b\d+\s*,?\s*)?\b{lat_loc_cues}\b[\w\s'\-]{{0,40}}?(?=[,.;]|\s+(?:before|pour|pls|for|w|et|and|tomorrow|demain)\b|$)")),
            lat_word: r(r"\b([A-Za-z]+)\b"),
            expl_ar: r(&format!(r"(?<![ء-ي]){}\s+({ar_word}(?:\s+{ar_word}){{0,2}})", g("_EXPL_AR"))),
            kin_ar: r(&format!(r"(?<![ء-ي]){}\s+({ar_word}\s+(?:{al_word}|بن\s+{ar_word}|بنت\s+{ar_word}))", g("_KIN_AR"))),
            cue_lat_i: r(&format!(r"\b{}\s+({name})", g("_CUE_LAT_I"))),
            cue_lat_s: r(&format!(r"\b{}\s+({name})", g("_CUE_LAT_S"))),
            ben: r(&format!(r"\b(?:Ben|Bent|Ould|Ait)\s+{lat_cap}")),
            place_lat: ri(&format!(r"(?<![\w'])(?:{})(?:\s+\d{{1,2}})?(?![\w])", esc(&nj["place_lat_sorted"]))),
            place_ar: r(&format!(r"(?<![ء-ي])[وبلف]?(?:{})(?![ء-ي])", esc(&nj["place_ar_sorted"]))),
            l1: r(&format!(r"\b{}\s+(?:El\s+|Es\s+|Ez\s+|Ed\s+|En\s+)?{lat_cap}(?:\s+{lat_cap})?", g("_PLACE_PFX_LAT"))),
            l2: r(&format!(r"\b{}\s+(?:(?:la|le|l'|el|les|à|au)\s+)?({lat_cap}(?:\s+{lat_cap})?)", g("_RESID_LAT"))),
            l3_strong: r(&format!(r"\b{}\s+(?:(?:Mr|M\.|Mme|Mlle|Monsieur|Madame|Si|Sidi)\s+)?({name})", g("_REL_LAT_STRONG"))),
            l3_weak: r(&format!(r"\b{}\s+(?:(?:Mr|M\.|Mme|Mlle|Monsieur|Madame|Si|Sidi)\s+)?({name})", g("_REL_LAT_WEAK"))),
            l3b: r(&format!(r"\b{}\s+(?:(?:Mr|M\.|Mme|Mlle|Monsieur|Madame)\s+)?([A-ZÀ-Ý]{{3,}}(?:\s+[A-ZÀ-Ý]{{3,}}){{0,2}})\b", g("_REL_LAT_STRONG"))),
            english: r(r"\b(?:the|and|of|how|what|why|is|are|for|with|to|in|on|a|an|vs|between|about)\b"),
            l5: r(&format!(r#"(?<=[a-zà-ÿ0-9,;:)"'] )({lat_cap}\s+{lat_cap})\b"#)),
            a1: r(&format!(r"(?<![ء-ي]){}\s+({ar_word})(?:\s+({ar_word}))?", g("_PLACE_PFX_AR"))),
            a2: r(&format!(r"(?<![ء-ي]){}\s+({ar_word})", g("_RESID_AR"))),
            a3: r(&format!(r"(?<![ء-ي]){}\s+({ar_word}\s+(?:{al_word}|بن\s+{ar_word}))", g("_REL_AR_EXTRA"))),
            call: r(&format!(r"(?<![ء-ي]){}\s+({ar_word})(?:\s+({al_word}))?", g("_CALL_AR"))),
        };
        let pj = &j["pii"];
        let sj = &j["secrets"];
        Rules {
            strip: j["normalize"]["strip"].as_array().unwrap().iter().map(|x| s(x).chars().next().unwrap()).collect(),
            spaced: c(&j["normalize"]["spaced"]),
            lookalike: c(&pj["lookalike"]),
            patterns: pj["patterns"].as_array().unwrap().iter().map(|p| (leak(s(&p[0])), c(&p[1]))).collect(),
            b64: c(&pj["b64"]),
            hex: c(&pj["hex"]),
            pct: c(&pj["pct"]),
            pem: c(&sj["pem"]),
            tokens: sj["tokens"].as_array().unwrap().iter().map(|v| c(v)).collect(),
            url_cred: c(&sj["url_cred"]),
            label: c(&sj["label"]),
            label_filler: c(&sj["label_filler"]),
            flag: c(&sj["flag"]),
            placeholder: c(&sj["placeholder"]),
            entropy_cand: c(&sj["entropy_cand"]),
            n,
            t,
        }
    })
}

// ------------------------------------------------------------------------------------------------
// helpers
// ------------------------------------------------------------------------------------------------
/// byte offset -> char offset table for one string
struct Pos {
    b2c: Vec<usize>,
}

impl Pos {
    fn new(s: &str) -> Pos {
        let mut b2c = vec![0usize; s.len() + 1];
        let mut ci = 0;
        for (bi, ch) in s.char_indices() {
            for k in 0..ch.len_utf8() {
                b2c[bi + k] = ci;
            }
            ci += 1;
        }
        b2c[s.len()] = ci;
        Pos { b2c }
    }
    fn c(&self, b: usize) -> usize {
        self.b2c[b]
    }
}

fn fail() {
    FAILED.with(|f| f.set(true));
}

/// every match: (byte start, byte end) — a regex runtime error marks the text as unverified
fn spans(rx: &Regex, text: &str) -> Vec<(usize, usize)> {
    let mut v = Vec::new();
    for m in rx.find_iter(text) {
        match m {
            Ok(m) => v.push((m.start(), m.end())),
            Err(_) => {
                fail();
                break;
            }
        }
    }
    v
}

fn caps<'t>(rx: &Regex, text: &'t str) -> Vec<fancy_regex::Captures<'t, str>> {
    let mut v = Vec::new();
    for m in rx.captures_iter(text) {
        match m {
            Ok(m) => v.push(m),
            Err(_) => {
                fail();
                break;
            }
        }
    }
    v
}

fn is_match(rx: &Regex, text: &str) -> bool {
    rx.is_match(text).unwrap_or_else(|_| {
        fail();
        false
    })
}

fn py_isspace(c: char) -> bool {
    in_ranges(&rules().t.space, c)
}

/// Python str.split() with no argument
fn py_split(s: &str) -> Vec<&str> {
    s.split(py_isspace).filter(|w| !w.is_empty()).collect()
}

fn clen(s: &str) -> usize {
    s.chars().count()
}

fn lower(s: &str) -> String {
    s.to_lowercase()
}

// ------------------------------------------------------------------------------------------------
// normalize.py
// ------------------------------------------------------------------------------------------------
fn normalize(text: &str) -> (Vec<char>, Vec<usize>) {
    let r = rules();
    let mut out = Vec::with_capacity(text.len());
    let mut idx = Vec::with_capacity(text.len());
    for (i, ch) in text.chars().enumerate() {
        if r.strip.contains(&ch) || in_ranges(&r.t.cf, ch) {
            continue;
        }
        if ch.is_ascii() {
            out.push(ch);
            idx.push(i);
        } else {
            for c in std::iter::once(ch).nfkc() {
                out.push(c);
                idx.push(i);
            }
        }
    }
    if out.contains(&' ') {
        let joined: String = out.iter().collect();
        let pos = Pos::new(&joined);
        let mut keep = vec![true; out.len()];
        for (bs, be) in spans(&r.spaced, &joined) {
            for i in pos.c(bs)..pos.c(be) {
                if out[i] == ' ' {
                    keep[i] = false;
                }
            }
        }
        if keep.iter().any(|k| !k) {
            let (o2, i2) = out.iter().zip(idx.iter()).zip(keep.iter()).filter(|(_, k)| **k).map(|((c, i), _)| (*c, *i)).unzip();
            return (o2, i2);
        }
    }
    (out, idx)
}

fn to_original(idx: &[usize], s: usize, e: usize) -> (usize, usize) {
    if idx.is_empty() || s >= e {
        return (0, 0);
    }
    (idx[s], idx[e - 1] + 1)
}

fn fold_digits(chars: &mut [char]) {
    let d = &rules().t.decimal;
    for c in chars.iter_mut() {
        if (*c as u32) > 0x7f {
            if let Ok(k) = d.binary_search_by_key(&(*c as u32), |x| x.0) {
                *c = (b'0' + d[k].1) as char;
            }
        }
    }
}

fn fold_lookalikes(s: &str) -> String {
    let r = rules();
    let mut out = String::with_capacity(s.len());
    let mut last = 0;
    for (bs, be) in spans(&r.lookalike, s) {
        out.push_str(&s[last..bs]);
        out.push(if matches!(&s[bs..be], "O" | "o") { '0' } else { '1' });
        last = be;
    }
    out.push_str(&s[last..]);
    out
}

// ------------------------------------------------------------------------------------------------
// secrets.py
// ------------------------------------------------------------------------------------------------
fn entropy(v: &str) -> f64 {
    let chars: Vec<char> = v.chars().collect();
    let n = chars.len() as f64;
    let mut seen: Vec<char> = chars.clone();
    seen.sort_unstable();
    seen.dedup();
    -seen.iter().map(|c| {
        let p = chars.iter().filter(|x| *x == c).count() as f64 / n;
        p * p.log2()
    }).sum::<f64>()
}

fn find_secrets(text: &str, pos: &Pos) -> Vec<(usize, usize)> {
    let r = rules();
    let mut out: Vec<(usize, usize)> = Vec::new();
    out.extend(spans(&r.pem, text));
    for rx in &r.tokens {
        out.extend(spans(rx, text));
    }
    for m in caps(&r.url_cred, text) {
        let g = m.get(1).unwrap();
        out.push((g.start(), g.end()));
    }
    for rx in [&r.label, &r.label_filler] {
        for m in caps(rx, text) {
            let g = m.get(1).unwrap();
            if !is_match(&r.placeholder, g.as_str()) {
                out.push((g.start(), g.end()));
            }
        }
    }
    for m in caps(&r.flag, text) {
        let g = m.get(1).filter(|g| !g.as_str().is_empty()).or_else(|| m.get(2)).unwrap();
        out.push((g.start(), g.end()));
    }
    for (bs, be) in spans(&r.entropy_cand, text) {
        let v = &text[bs..be];
        if v.chars().any(|c| c.is_ascii_alphabetic())
            && v.chars().any(|c| c.is_ascii_digit())
            && !v.chars().all(|c| c.is_ascii_hexdigit() || c == '-')
            && entropy(v) >= 4.2
        {
            out.push((bs, be));
        }
    }
    let mut cs: Vec<(usize, usize)> = out.into_iter().map(|(a, b)| (pos.c(a), pos.c(b))).collect();
    cs.sort_unstable();
    cs.dedup();
    cs
}

// ------------------------------------------------------------------------------------------------
// pii.py number checks and encoded blobs
// ------------------------------------------------------------------------------------------------
fn cpf_ok(d: &[u8]) -> bool {
    if d.len() != 11 || d.iter().all(|x| *x == d[0]) {
        return false;
    }
    for n in [9usize, 10] {
        let total: u32 = (0..n).map(|i| d[i] as u32 * (n as u32 + 1 - i as u32)).sum();
        if d[n] as u32 != (total * 10 % 11) % 10 {
            return false;
        }
    }
    true
}

fn cnpj_ok(d: &[u8]) -> bool {
    if d.len() != 14 || d.iter().all(|x| *x == d[0]) {
        return false;
    }
    let w1 = [5u32, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    let w2 = [6u32, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    for (n, w) in [(12usize, &w1[..]), (13, &w2[..])] {
        let r: u32 = (0..n).map(|i| d[i] as u32 * w[i]).sum::<u32>() % 11;
        if d[n] as u32 != if r < 2 { 0 } else { 11 - r } {
            return false;
        }
    }
    true
}

fn luhn_ok(d: &[u8]) -> bool {
    let (mut total, mut alt) = (0u32, false);
    for &x in d.iter().rev() {
        let mut v = x as u32;
        if alt {
            v = if v > 4 { v * 2 - 9 } else { v * 2 };
        }
        total += v;
        alt = !alt;
    }
    total % 10 == 0
}

fn b64_val(c: u8) -> Option<u8> {
    match c {
        b'A'..=b'Z' => Some(c - b'A'),
        b'a'..=b'z' => Some(c - b'a' + 26),
        b'0'..=b'9' => Some(c - b'0' + 52),
        b'+' | b'-' => Some(62),
        b'/' | b'_' => Some(63),
        _ => None,
    }
}

fn b64_decode(raw: &str) -> Option<Vec<u8>> {
    let pad = raw.trim_end_matches('=');
    let vals: Vec<u8> = pad.bytes().filter_map(b64_val).collect();
    if vals.len() % 4 == 1 {
        return None;
    }
    let mut out = Vec::with_capacity(vals.len() * 3 / 4);
    for ch in vals.chunks(4) {
        let mut acc: u32 = 0;
        for (k, v) in ch.iter().enumerate() {
            acc |= (*v as u32) << (18 - 6 * k);
        }
        let nbytes = ch.len() * 6 / 8;
        for k in 0..nbytes {
            out.push((acc >> (16 - 8 * k)) as u8);
        }
    }
    Some(out)
}

fn hex_decode(raw: &str) -> Option<Vec<u8>> {
    let b = raw.as_bytes();
    (0..b.len()).step_by(2).map(|i| u8::from_str_radix(std::str::from_utf8(&b[i..i + 2]).ok()?, 16).ok()).collect()
}

fn pct_decode(raw: &str) -> String {
    let b = raw.as_bytes();
    let mut out = Vec::with_capacity(b.len());
    let mut i = 0;
    while i < b.len() {
        if b[i] == b'%' && i + 3 <= b.len() && b[i + 1].is_ascii_hexdigit() && b[i + 2].is_ascii_hexdigit() {
            out.push(u8::from_str_radix(std::str::from_utf8(&b[i + 1..i + 3]).unwrap(), 16).unwrap());
            i += 3;
            continue;
        }
        out.push(b[i]);
        i += 1;
    }
    String::from_utf8_lossy(&out).into_owned()
}

fn decoded_candidates(norm: &str, pos: &Pos) -> Vec<(usize, usize, String)> {
    let r = rules();
    let mut out = Vec::new();
    let mut n = 0;
    for (rx, kind) in [(&r.b64, 0u8), (&r.hex, 1), (&r.pct, 2)] {
        for (bs, be) in spans(rx, norm) {
            n += 1;
            let (cs, ce) = (pos.c(bs), pos.c(be));
            if n > 20 || ce - cs > 4000 {
                return out;
            }
            let raw = &norm[bs..be];
            let dec = match kind {
                0 => b64_decode(raw).and_then(|d| String::from_utf8(d).ok()),
                1 => hex_decode(raw).and_then(|d| String::from_utf8(d).ok()),
                _ => Some(pct_decode(raw)),
            };
            let Some(dec) = dec else { continue };
            let len = clen(&dec);
            if len >= 6 {
                let ok = dec.chars().filter(|c| in_ranges(&r.t.printable, *c) || *c == '\n' || *c == '\t').count();
                if ok as f64 / len as f64 >= 0.95 {
                    out.push((cs, ce, dec));
                }
            }
        }
    }
    out
}

// ------------------------------------------------------------------------------------------------
// detect()
// ------------------------------------------------------------------------------------------------
/// Rules-only detection, same as `gateway.pii.detect(text)` with no LLM, no Presidio, no terms, no tagger.
pub fn detect(text: &str) -> Vec<Entity> {
    FAILED.with(|f| f.set(false));
    let mut out = detect_depth(text, 0);
    if FAILED.with(|f| f.get()) {
        out.insert(0, Entity { etype: "UNVERIFIED", start: 0, end: 0 });
    }
    out
}

fn detect_depth(text: &str, depth: u8) -> Vec<Entity> {
    let r = rules();
    let (mut nc, idx) = normalize(text);
    fold_digits(&mut nc);
    let norm: String = nc.iter().collect();
    let pos = Pos::new(&norm);
    let mut taken = vec![false; nc.len()];
    let mut found: Vec<Entity> = Vec::new();
    let take = |t: &'static str, s: usize, e: usize, taken: &mut Vec<bool>, found: &mut Vec<Entity>| -> bool {
        if taken[s..e.max(s)].iter().any(|x| *x) {
            return false;
        }
        for i in s..e {
            taken[i] = true;
        }
        let (os, oe) = to_original(&idx, s, e);
        found.push(Entity { etype: t, start: os, end: oe });
        true
    };
    for (s, e) in find_secrets(&norm, &pos) {
        take("SECRET", s, e, &mut taken, &mut found);
    }
    let numtext = fold_lookalikes(&norm);
    let npos = Pos::new(&numtext);
    for (etype, rx) in &r.patterns {
        for (bs, be) in spans(rx, &numtext) {
            let (s, e) = (npos.c(bs), npos.c(be));
            if taken[s..e].iter().any(|x| *x) {
                continue;
            }
            let digits: Vec<u8> = numtext[bs..be].bytes().filter(|b| b.is_ascii_digit()).map(|b| b - b'0').collect();
            let ok = match *etype {
                "IBAN" => digits.len() >= 10,
                "CARD" => (13..=19).contains(&digits.len()) && luhn_ok(&digits),
                "CPF" => cpf_ok(&digits),
                "CNPJ" => cnpj_ok(&digits),
                "RIB" => digits.len() == 20,
                _ => true,
            };
            if ok {
                take(etype, s, e, &mut taken, &mut found);
            }
        }
    }
    if depth == 0 {
        for (s, e, dec) in decoded_candidates(&norm, &pos) {
            if taken[s..e].iter().any(|x| *x) {
                continue;
            }
            if detect_depth(&dec, 1).iter().any(|x| x.etype != "UNVERIFIED") {
                take("ENCODED", s, e, &mut taken, &mut found);
            }
        }
    }
    let mut ns = find_names_locations(&norm, &pos);
    ns.sort_by(|a, b| a.1.cmp(&b.1).then((b.2 - b.1).cmp(&(a.2 - a.1))));
    for (t, s, e, _) in ns {
        take(t, s, e, &mut taken, &mut found);
    }
    found.sort_by_key(|x| x.start);
    found
}

/// Replace each entity with a placeholder like [PHONE_1], same as gateway.pii.redact (mapping omitted).
pub fn redact(text: &str) -> String {
    let chars: Vec<char> = text.chars().collect();
    let mut counters: std::collections::HashMap<&str, usize> = Default::default();
    let mut out = String::with_capacity(text.len());
    let mut last = 0;
    for e in detect(text) {
        if e.etype == "UNVERIFIED" || e.start < last {
            continue;
        }
        let k = counters.entry(e.etype).or_insert(0);
        *k += 1;
        out.extend(&chars[last..e.start]);
        out.push_str(&format!("[{}_{}]", e.etype, k));
        last = e.end;
    }
    out.extend(&chars[last..]);
    out
}

// ------------------------------------------------------------------------------------------------
// names.py
// ------------------------------------------------------------------------------------------------
type Span = (&'static str, usize, usize, bool);

fn strip_prefix<'a>(n: &Names, w: &'a str) -> (&'a str, usize) {
    if n.first_ar.contains(w) || n.cities_ar.contains(w) {
        return (w, 0);
    }
    for p in ['و', 'ل', 'ب', 'ف'] {
        if let Some(rest) = w.strip_prefix(p) {
            if n.first_ar.contains(rest) || n.cities_ar.contains(rest) {
                return (rest, 1);
            }
        }
    }
    (w, 0)
}

struct Tok<'a> {
    s: usize,
    e: usize,
    bs: usize,
    be: usize,
    w: &'a str,
}

fn find_names_locations(text: &str, pos: &Pos) -> Vec<Span> {
    let n = &rules().n;
    let mut sp: Vec<Span> = Vec::new();
    let toks: Vec<Tok> = spans(&n.ar_word, text)
        .into_iter()
        .map(|(bs, be)| Tok { s: pos.c(bs), e: pos.c(be), bs, be, w: &text[bs..be] })
        .collect();

    // Arabic person names: title + 1-2 words, or lexicon first name + family words
    for i in 0..toks.len() {
        let t = &toks[i];
        let (base, off) = strip_prefix(n, t.w);
        let is_title = is_match(&n.ar_title_full, t.w);
        if is_title || n.first_ar.contains(base) {
            let start = if is_title { t.s } else { t.s + off };
            let (mut end, mut endb, mut j, mut extra) = (t.e, t.be, i + 1, 0i32);
            while j < toks.len() && extra < 2 {
                let nt = &toks[j];
                let gap = &text[endb..nt.bs];
                if gap.is_empty() || !gap.chars().all(py_isspace) || n.stop_ar.contains(nt.w) || n.cities_ar.contains(nt.w) {
                    break;
                }
                if is_title || nt.w.starts_with("ال") || n.first_ar.contains(nt.w) || ["بن", "بنت", "ابن", "بنعلي"].contains(&nt.w) {
                    end = nt.e;
                    endb = nt.be;
                    j += 1;
                    extra += 1;
                    if ["بن", "بنت", "ابن"].contains(&nt.w) {
                        extra -= 1;
                    }
                    continue;
                }
                break;
            }
            if is_title && end == t.e {
                continue;
            }
            sp.push(("PER", start, end, is_title || end > t.e));
        }
    }

    // Latin person names
    for (bs, be) in spans(&n.lat_title, text) {
        sp.push(("PER", pos.c(bs), pos.c(be), true));
    }
    for m in caps(&n.lat_first, text) {
        let g = m.get(1).unwrap();
        if n.first_lat.contains(&lower(g.as_str())) {
            let me = m.get(0).unwrap().end();
            let tail = n.lat_tail.find(&text[me..]).unwrap_or_else(|_| {
                fail();
                None
            });
            let endb = me + tail.map(|t| t.end()).unwrap_or(0);
            let (s, e0, e) = (pos.c(m.get(0).unwrap().start()), pos.c(me), pos.c(endb));
            sp.push(("PER", s, e, e > e0));
        }
    }

    // Arabic locations: cue word + up to 3 words (+ optional ", city")
    for (bs, be) in spans(&n.ar_loc, text) {
        sp.push(("LOC", pos.c(bs), pos.c(be), true));
    }
    for t in &toks {
        let (base, off) = strip_prefix(n, t.w);
        if n.cities_ar.contains(base) {
            sp.push(("LOC", t.s + off, t.e, false));
        }
    }
    // Latin locations
    for (bs, be) in spans(&n.lat_loc, text) {
        sp.push(("LOC", pos.c(bs), pos.c(be), true));
    }
    for (bs, be) in spans(&n.lat_word, text) {
        if n.cities_lat.contains(&lower(&text[bs..be])) {
            sp.push(("LOC", pos.c(bs), pos.c(be), false));
        }
    }

    extra_rules(n, text, pos, &toks, &mut sp);
    shape_rules(n, text, pos, &mut sp);
    sp.retain(|x| !(x.0 == "PER" && ambiguous_only(n, &text_slice(text, pos, x.1, x.2))));
    sp
}

fn text_slice(text: &str, _pos: &Pos, s: usize, e: usize) -> String {
    text.chars().skip(s).take(e.saturating_sub(s)).collect()
}

fn keep_until<'a>(words: &[&'a str], stop: impl Fn(&str) -> bool) -> Vec<&'a str> {
    let mut keep = Vec::new();
    for w in words {
        if stop(w) {
            break;
        }
        keep.push(*w);
    }
    keep
}

fn joined_len(words: &[&str]) -> usize {
    words.iter().map(|w| clen(w)).sum::<usize>() + words.len().saturating_sub(1)
}

fn extra_rules(n: &Names, text: &str, pos: &Pos, toks: &[Tok], sp: &mut Vec<Span>) {
    // 1. Arabic explicit name cue: "اسمي X Y"
    for m in caps(&n.expl_ar, text) {
        let g = m.get(1).unwrap();
        let words = py_split(g.as_str());
        let keep = keep_until(&words, |w| n.stop_ar.contains(w) || n.cities_ar.contains(w));
        if !keep.is_empty() {
            let s = pos.c(g.start());
            sp.push(("PER", s, s + joined_len(&keep), true));
        }
    }
    // 2. kinship / "call X" cue + name-shaped pair
    for m in caps(&n.kin_ar, text) {
        let g = m.get(1).unwrap();
        let first = py_split(g.as_str())[0];
        if n.stop_ar.contains(first) || n.cities_ar.contains(first) {
            continue;
        }
        sp.push(("PER", pos.c(g.start()), pos.c(g.end()), true));
    }
    // 3. Latin explicit cue + capitalised name
    for rx in [&n.cue_lat_i, &n.cue_lat_s] {
        for m in caps(rx, text) {
            let g = m.get(1).unwrap();
            let words = py_split(g.as_str());
            if n.not_name_lat.contains(words[0]) || n.cities_lat.contains(&lower(words[0])) {
                continue;
            }
            let keep = keep_until(&words, |w| n.not_name_lat.contains(w));
            if !keep.is_empty() {
                let s = pos.c(g.start());
                sp.push(("PER", s, s + joined_len(&keep), true));
            }
        }
    }
    // 4. Ben / Bent / Ould / Ait + Capitalised, unless it is a place
    for (bs, be) in spans(&n.ben, text) {
        if n.tn_places_lat.contains(&lower(&text[bs..be])) {
            continue;
        }
        sp.push(("PER", pos.c(bs), pos.c(be), true));
    }
    // 5. surname lexicons (weak)
    for m in caps(&n.lat_first, text) {
        let g = m.get(1).unwrap();
        if n.surnames_lat.contains(&lower(g.as_str())) {
            let w = m.get(0).unwrap();
            sp.push(("PER", pos.c(w.start()), pos.c(w.end()), false));
        }
    }
    for t in toks {
        let (base, off) = strip_prefix(n, t.w);
        if n.surnames_ar.contains(base) {
            sp.push(("PER", t.s + off, t.e, false));
        }
    }
    // 6. multi-word / numbered place names
    for (bs, be) in spans(&n.place_lat, text) {
        sp.push(("LOC", pos.c(bs), pos.c(be), false));
    }
    for (bs, be) in spans(&n.place_ar, text) {
        let whole = &text[bs..be];
        let first = whole.chars().next().unwrap();
        let mut a = pos.c(bs);
        if "وبلف".contains(first) && !n.tn_places_ar.contains(whole) && n.tn_places_ar.contains(&whole[first.len_utf8()..]) {
            a += 1;
        }
        sp.push(("LOC", a, pos.c(be), false));
    }
}

fn shape_rules(n: &Names, text: &str, pos: &Pos, sp: &mut Vec<Span>) {
    let low = lower(text);
    let trim = |words: &[&str]| -> usize {
        let k = keep_until(words, |w| n.not_name_lat.contains(w) || n.brands_lat.contains(&lower(w)));
        joined_len(&k) + if k.is_empty() { usize::MAX / 2 } else { 0 }
    };
    // L1. Latin place prefixes
    for (bs, be) in spans(&n.l1, text) {
        let mut words = py_split(&text[bs..be]);
        let last = words[words.len() - 1];
        if n.brands_lat.contains(&lower(last)) || n.not_name_lat.contains(last) {
            words.pop();
        }
        if words.len() >= 2 {
            let s = pos.c(bs);
            sp.push(("LOC", s, s + joined_len(&words), true));
        }
    }
    // L2. residence cue + capitalised place
    for m in caps(&n.l2, text) {
        let g = m.get(1).unwrap();
        let l = trim(&py_split(g.as_str()));
        if l < usize::MAX / 4 {
            let a = pos.c(g.start());
            sp.push(("LOC", a, a + l, true));
        }
    }
    // L3. relation / client cue + capitalised name
    for (rx, strong) in [(&n.l3_strong, true), (&n.l3_weak, false)] {
        for m in caps(rx, text) {
            let g = m.get(1).unwrap();
            let l = trim(&py_split(g.as_str()));
            if l < usize::MAX / 4 {
                let a = pos.c(g.start());
                sp.push(("PER", a, a + l, strong));
            }
        }
    }
    // L3b. strong cues + ALL-CAPS surname(s)
    for m in caps(&n.l3b, text) {
        let g = m.get(1).unwrap();
        let any = py_split(g.as_str()).iter().any(|w| {
            let lw = lower(w);
            !n.brands_lat.contains(&lw) && !n.not_name_lat.contains(*w) && !n.tagger_ignore.contains(&lw)
        });
        if any {
            let a = pos.c(g.start());
            sp.push(("PER", a, a + clen(g.as_str()), true));
        }
    }
    // L5. two capitalised words mid-sentence: weak name evidence
    let english = spans(&n.english, &low).len() >= 2;
    if !english {
        for m in caps(&n.l5, text) {
            let g = m.get(1).unwrap();
            let bad = py_split(g.as_str()).iter().any(|x| {
                let lx = lower(x);
                n.not_name_lat.contains(*x) || n.brands_lat.contains(&lx) || n.cities_lat.contains(&lx)
            });
            if !bad {
                sp.push(("PER", pos.c(g.start()), pos.c(g.end()), false));
            }
        }
    }
    // A1. Arabic place prefixes
    for m in caps(&n.a1, text) {
        let w1 = m.get(1).unwrap();
        if n.stop_ar.contains(w1.as_str()) || n.not_place_ar.contains(w1.as_str()) || w1.as_str().chars().all(|c| c.is_ascii_digit()) {
            continue;
        }
        sp.push(("LOC", pos.c(m.get(0).unwrap().start()), pos.c(w1.end()), true));
    }
    // A2. residence cue + place word
    for m in caps(&n.a2, text) {
        let w = m.get(1).unwrap();
        let ws = w.as_str();
        if n.stop_ar.contains(ws) || n.not_place_ar.contains(ws) || n.first_ar.contains(ws) {
            continue;
        }
        sp.push(("LOC", pos.c(w.start()), pos.c(w.end()), true));
    }
    // A3. wider kin / client cues + name-shaped pair, and "call X" + a bare name
    for m in caps(&n.a3, text) {
        let g = m.get(1).unwrap();
        let first = py_split(g.as_str())[0];
        if n.stop_ar.contains(first) || n.cities_ar.contains(first) || first.starts_with("ال") {
            continue;
        }
        sp.push(("PER", pos.c(g.start()), pos.c(g.end()), true));
    }
    for m in caps(&n.call, text) {
        let w = m.get(1).unwrap();
        let ws = w.as_str();
        if n.stop_ar.contains(ws) || n.not_place_ar.contains(ws) || ws.starts_with("ال") || n.cities_ar.contains(ws) || clen(ws) < 3 {
            continue;
        }
        let g2 = m.get(2);
        let end = match g2 {
            Some(g) if !n.stop_ar.contains(g.as_str()) => g.end(),
            _ => w.end(),
        };
        sp.push(("PER", pos.c(w.start()), pos.c(end), g2.is_some()));
    }
}

fn ambiguous_only(n: &Names, span: &str) -> bool {
    let toks = py_split(span);
    let base = if toks.is_empty() { "" } else { strip_prefix(n, toks[0]).0 };
    if !n.ambig_ar.contains(base) {
        return false;
    }
    if toks.len() > 1 && (n.surnames_ar.contains(toks[1]) || ["بن", "بنت", "ابن"].contains(&toks[1])) {
        return false;
    }
    true
}
