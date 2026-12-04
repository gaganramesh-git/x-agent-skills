#!/usr/bin/env python3
"""
xlen.py - count a draft the way X counts it, one post at a time.

X weighs characters: most Latin text counts 1, CJK and most other scripts
count 2, every link counts 23 whatever its length, and each emoji counts 2.
Separate the posts of a thread with a line holding only ---.

Usage
  python3 xlen.py draft.txt              # 280 limit (standard account)
  python3 xlen.py draft.txt --limit 25000  # Premium long post
  pbpaste | python3 xlen.py -
Exit code 1 if any post is over the limit.
"""
import argparse
import re
import sys
import unicodedata

# shortcut: only http(s):// and www. links are detected; X also links bare
# domains like example.com, so those count by length here. Upgrade by porting
# twitter-text's TLD list if that matters.
URL_RE = re.compile(r"https?://\S+|www\.\S+")
PICTO = "\U0001F000-\U0001FAFF⌀-⏿☀-➿⬀-⯿"
# Text-default symbols (©, ™, ↔ ...) are emoji only when followed by U+FE0F.
TEXT_DEFAULT = "©®‼⁉™ℹ↔-↪Ⓜ▪-◾⤴⤵〰〽㊗㊙"
TAIL = "(?:\uFE0F|[\U0001F3FB-\U0001F3FF]|[\U000E0020-\U000E007F]|\u200D[" + PICTO + "]\uFE0F?)*"
EMOJI_RE = re.compile(
    "[\U0001F1E6-\U0001F1FF]{2}"   # flags
    "|[#*0-9]\uFE0F?\u20E3"          # keycaps: digit, #, * + U+20E3
    "|[" + TEXT_DEFAULT + "]\uFE0F" + TAIL
    + "|[" + PICTO + "]" + TAIL
)
# twitter-text v3 ranges that weigh 1; everything else weighs 2.
LIGHT = [(0, 4351), (8192, 8205), (8208, 8223), (8242, 8247)]


def weight(text):
    text = unicodedata.normalize("NFC", text)
    n = 0
    text, k = URL_RE.subn("", text)
    n += 23 * k
    text, k = EMOJI_RE.subn("", text)
    n += 2 * k
    for ch in text:
        cp = ord(ch)
        n += 1 if any(a <= cp <= b for a, b in LIGHT) else 2
    return n


def split_posts(text):
    return [p.strip() for p in re.split(r"(?m)^\s*---\s*$", text) if p.strip()]


def main():
    ap = argparse.ArgumentParser(description="Count a draft the way X does.")
    ap.add_argument("input", nargs="?", default="-")
    ap.add_argument("--limit", type=int, default=280)
    a = ap.parse_args()
    raw = sys.stdin.read() if a.input == "-" else open(a.input, encoding="utf-8").read()
    posts = split_posts(raw)
    over = 0
    for i, p in enumerate(posts, 1):
        w = weight(p)
        flag = "OVER" if w > a.limit else "ok"
        over += w > a.limit
        print(f"  post {i:>2}  {w:>5}/{a.limit}  {flag}   {p.splitlines()[0][:50]}")
    print(f"  {len(posts)} post(s), {over} over the limit")
    sys.exit(1 if over else 0)


if __name__ == "__main__":
    main()
