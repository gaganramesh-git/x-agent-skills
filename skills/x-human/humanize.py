#!/usr/bin/env python3
"""
humanize.py - clean the mechanical fingerprint out of a draft, and point at
everything else that needs a human (or the agent) to rewrite.

Originally from linkedin-agent-skill by Jake Schincariol (MIT). Adapted for X.

The rule: this script only makes changes that cannot change what a post means.

  FIXED      invisible characters (zero-width spaces, soft hyphens, BOMs, tag
             characters; joiners inside emoji are kept), hard spaces, curly
             quotes, the ellipsis character, primes, en dash -> hyphen, and a
             bullet character at the start of a line -> "- ".
  REPORTED   every em dash, every stock word or phrase from slop.json (with a
             plain-English hint), and every structural tell - each with its
             line number. Whether "hence", "testament to" or an em dash is
             slop depends on the sentence, so a regex never rewrites them.

Usage
  python3 humanize.py draft.txt
  python3 humanize.py draft.txt --report
  pbpaste | python3 humanize.py - --report
  python3 humanize.py draft.txt --json
  python3 humanize.py draft.txt -o clean.txt
"""

import argparse
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
LEX = os.path.join(HERE, "slop.json")

# Invisible characters are junk only where they carry nothing. Inside Persian
# (ZWNJ), Indic scripts and emoji (ZWJ) or Thai (ZWSP) a single one is spelling,
# so only a single one between plain ASCII, or any run of 2+, is removed. Bidi
# marks (LRM/RLM/ALM) are never touched.
JUNK = "\u200b\u200c\u200d\u2060\ufeff\u00ad\u180e"
JUNK_RUN_RE = re.compile("[" + JUNK + "]{2,}")
JUNK_RE = re.compile(r"(?<![^\x00-\x7f])[" + JUNK + r"](?![^\x00-\x7f])")
# Tag characters are hidden text, except the three RGI subdivision flags
# (England, Scotland, Wales) after U+1F3F4.
TAG_RE = re.compile("(\U0001F3F4\U000E0067\U000E0062(?:\U000E0065\U000E006E\U000E0067|"
                    "\U000E0073\U000E0063\U000E0074|\U000E0077\U000E006C\U000E0073)\U000E007F)"
                    "|[\U000E0000-\U000E007F]")
# Variation selectors: one is kept after an emoji-like base (U+FE00-FE0F) or a CJK
# ideograph (also U+E0100-E01EF ideographic variants); runs and strays carry data.
VS_RUN_RE = re.compile("[\ufe00-\ufe0f\U000E0100-\U000E01EF]+")
SPACE_RE = re.compile("[\u00a0\u202f\u2009\u2007\u2003\u2002]")
# Links (minus trailing punctuation) and `code` spans are never changed.
PROTECT_RE = re.compile(r"(`[^`\n]*`|(?<![^\s(\"'\u201c\u2018])(?:https?://|www\.)\S+?"
                        r"(?=[.,;:!?)\]}'\"\u2019\u201d\u2026]*(?:\s|$)))")
CJK = "\u3000-\u303f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uff00-\uffef"
EM_RE = re.compile("(?<![" + CJK + "\u2014])\u2014+(?![" + CJK + "\u2014])")  # a run counts once; not in CJK
SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")

# Changes that cannot alter meaning. Everything else is only reported.
SAFE = {"\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201c": '"', "\u201d": '"', "\u201e": '"',
        "\u2026": "...", "\u2032": "'", "\u2033": '"'}
FLAG_CHARS = {"—": "em dash", "·": "middle dot", "→": "arrow"}


def load_lexicon(path=LEX):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _line(text, pos):
    return text.count("\n", 0, pos) + 1


def count_junk(text):
    """How many invisible characters humanize removes (detect.py uses this, so they agree)."""
    return sum(h["count"] for h in pass_invisible(pass_typographic(text)[0])[1])


def _vs_ok(text, m):
    prev = text[m.start() - 1] if m.start() else ""
    if len(m.group(0)) != 1 or not prev:
        return False
    cp, p = ord(m.group(0)), ord(prev)
    cjk = 0x3400 <= p <= 0x9FFF or 0x20000 <= p <= 0x3FFFF
    emojiish = p >= 0x1F000 or 0x2000 <= p <= 0x2BFF or prev in "#*0123456789\u00a9\u00ae\u3030\u303d\u3297\u3299"
    return cjk if cp >= 0xE0100 else (emojiish or cjk)


def pass_invisible(text):
    """Remove known hidden-text carriers; keep the invisibles that are spelling."""
    hits = []

    def note(label, n):
        if n:
            hits.append({"name": label, "count": n, "action": "delete"})

    note("hidden Unicode tag characters (not a flag)", sum(1 for m in TAG_RE.finditer(text) if not m.group(1)))
    text = TAG_RE.sub(lambda m: m.group(1) or "", text)
    bad = [m for m in VS_RUN_RE.finditer(text) if not _vs_ok(text, m)]
    note("stray or stacked variation selectors", sum(len(m.group(0)) for m in bad))
    text = VS_RUN_RE.sub(lambda m: m.group(0) if _vs_ok(text, m) else "", text)
    note("runs of zero-width characters", sum(len(m.group(0)) for m in JUNK_RUN_RE.finditer(text)))
    text = JUNK_RUN_RE.sub("", text)
    note("zero-width / soft-hyphen junk between plain text", len(JUNK_RE.findall(text)))
    text = JUNK_RE.sub("", text)
    return text, hits


def _typo(seg, hits):
    seg, n = SPACE_RE.subn(" ", seg)
    hits["hard / narrow spaces"] = hits.get("hard / narrow spaces", 0) + n
    for ch, to in SAFE.items():
        n = seg.count(ch)
        if n:
            key = f"{ch} {unicodedata.name(ch)}"
            hits[key] = hits.get(key, 0) + n
            seg = seg.replace(ch, to)
    n = seg.count("\u2013")
    if n:
        hits["\u2013 EN DASH"] = hits.get("\u2013 EN DASH", 0) + n
        seg = re.sub(r"(?<=\d)[ \t]*\u2013[ \t]*(?=\d)", "-", seg)  # 2 – 3 hours -> 2-3
        seg = seg.replace("\u2013", "-")
    seg, n = re.subn(r"(?m)^([ \t]*)\u2022+[ \t]*", r"\1- ", seg)
    hits["\u2022 BULLET at line start"] = hits.get("\u2022 BULLET at line start", 0) + n
    return seg


def pass_typographic(text):
    """Meaning-safe typography, outside links and `code` spans."""
    counts = {}
    parts = PROTECT_RE.split(text)
    text = "".join(p if i % 2 else _typo(p, counts) for i, p in enumerate(parts))
    return text, [{"name": k, "count": v, "to": "fixed"} for k, v in counts.items() if v]


def scan_lexicon(text, lex):
    """Every stock word or phrase, with its line and a hint. Nothing is replaced."""
    found = []
    taken = []  # spans already matched by a longer phrase
    for entry in sorted(lex["phrases"] + lex["words"], key=lambda e: len(e["find"]), reverse=True):
        pattern = re.compile(r"\b" + re.escape(entry["find"]).replace(r"\ ", r"\s+") + r"\b", re.IGNORECASE)
        for m in pattern.finditer(text):
            if any(m.start() < b and a < m.end() for a, b in taken):  # no overlaps
                continue
            taken.append(m.span())
            found.append({"line": _line(text, m.start()), "find": m.group(0),
                          "hint": entry["replace"] or "cut it", "family": entry.get("family", "")})
    return sorted(found, key=lambda h: h["line"])


def scan_chars(text):
    hits = [{"line": _line(text, m.start()), "char": "em dash" if len(m.group(0)) == 1 else "em dashes"}
            for m in EM_RE.finditer(text)]
    return hits + [{"line": _line(text, m.start()), "char": FLAG_CHARS[m.group(0)]}
                   for m in re.finditer("[\u00b7\u2192]", text)]


def scan_structures(text, lex):
    flags = []
    for s in lex["structures"]:
        try:
            pattern = re.compile(s["regex"], re.MULTILINE)
        except re.error:
            continue
        found = pattern.findall(text)
        if found:
            flags.append({"name": s["name"], "count": len(found), "fix": s["fix"]})
    # Sentence-length uniformity is structural too.
    lens = [len(s.split()) for s in SENT_RE.findall(text) if len(s.split()) > 2]
    if len(lens) >= 6:  # fewer sentences is too little to call uniform
        mean = sum(lens) / len(lens)
        var = sum((n - mean) ** 2 for n in lens) / len(lens)
        cv = (var ** 0.5) / mean if mean else 0
        if cv < 0.35:
            flags.append({
                "name": f"Uniform sentence length (variation {cv:.2f})",
                "count": len(lens),
                "fix": "Break one sentence in half. Let another run long. Machines write even.",
            })
    return flags


def humanize(text, lex):
    text, typo = pass_typographic(text)  # first, so junk after a curly quote sits next to ASCII
    text, inv = pass_invisible(text)
    text = text.strip() + "\n"
    return text, {
        "invisible": inv,
        "typographic": typo,
        "rewrite": sorted(scan_chars(text) + scan_lexicon(text, lex), key=lambda h: h["line"]),
        "structures": scan_structures(text, lex),
    }


def render_report(report, out=sys.stderr):
    def head(title):
        print(f"\n{title}\n" + "-" * len(title), file=out)

    fixed = sum(h["count"] for h in report["invisible"] + report["typographic"])
    head("HUMANIZE REPORT")
    print(f"{fixed} safe fixes made, {len(report['rewrite'])} spots and "
          f"{len(report['structures'])} structural tells left for you to rewrite", file=out)
    if report["invisible"]:
        head("1. INVISIBLE CHARACTERS  (fixed)")
        for h in report["invisible"]:
            print(f"  {h['count']:>3}x  {h['name']}  -> {h['action']}", file=out)
    if report["typographic"]:
        head("2. TYPOGRAPHY  (fixed)")
        for h in report["typographic"]:
            print(f"  {h['count']:>3}x  {h['name']}  -> {h['to']}", file=out)
    if report["rewrite"]:
        head("3. REWRITE THESE  (not changed: the right fix depends on the sentence)")
        print("  line numbers are lines of the cleaned text", file=out)
        for h in report["rewrite"]:
            if "char" in h:
                print(f"  line {h['line']:>3}  {h['char']}  -> comma, colon, full stop or keep", file=out)
            else:
                print(f"  line {h['line']:>3}  {h['find']}  -> {h['hint']}", file=out)
    if report["structures"]:
        head("4. STRUCTURAL TELLS  (rewrite these yourself)")
        for h in report["structures"]:
            print(f"  {h['count']:>3}x  {h['name']}\n        {h['fix']}", file=out)
    if not any(report.values()):
        head("CLEAN")
        print("  Nothing to fix or flag.", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="Clean a draft safely and point at what to rewrite.")
    ap.add_argument("input", nargs="?", default="-", help="file, or - for stdin")
    ap.add_argument("-o", "--out", help="write cleaned text here instead of stdout")
    ap.add_argument("--report", action="store_true", help="print what changed and what to rewrite, to stderr")
    ap.add_argument("--json", action="store_true", help="emit {text, report} as JSON")
    ap.add_argument("--lexicon", default=LEX, help="path to slop.json")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    clean, report = humanize(raw, load_lexicon(args.lexicon))

    if args.json:
        print(json.dumps({"text": clean, "report": report}, indent=2, ensure_ascii=False))
        return
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(clean)
        except OSError as e:
            sys.exit(f"humanize.py: cannot write {args.out}: {e.strerror}")
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(clean)
    if args.report:
        render_report(report)


if __name__ == "__main__":
    main()
