"""Self-check for the x-human tools. Run: python3 -I tests/test_tools.py"""
import json
import os
import sys

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "x-human")
sys.path.insert(0, HERE)
import detect  # noqa: E402
import humanize  # noqa: E402
import xlen  # noqa: E402

lex = humanize.load_lexicon()

# xlen: X's weighting
assert xlen.weight("a" * 280) == 280
assert xlen.weight("https://example.com/" + "x" * 200) == 23
assert xlen.weight("hi 🚀") == 5
assert xlen.weight("🏳️‍🌈") == 2, xlen.weight("🏳️‍🌈")
assert xlen.weight("日本") == 4
assert xlen.split_posts("one\n---\ntwo\n") == ["one", "two"]

# humanize: safe fixes only; wording, emoji and links untouched; the rest is listed
out, rep = humanize.humanize("We delve into AI\u200b \u2014 fast. 🏳️‍🌈 https://a.co/x\u2014y \u201cok\u201d", lex)
assert "\u200b" not in out and '"ok"' in out
assert "delve into" in out and "\u2014 fast" in out and "https://a.co/x\u2014y" in out
assert "🏳️‍🌈" in out, repr(out)
assert {h.get("find") or h.get("char") for h in rep["rewrite"]} == {"delve into", "em dash"}
assert any(f["name"].startswith("Hashtag") for f in humanize.scan_structures("#a #b #c", lex))

# detect: a short tweet is scored on the checks that can judge it, not 50s
results, overall, verdict = detect.run("Shipped it. Took 3 weeks and $1,200.", lex)
assert results["BURSTINESS"][0] is None and verdict in {"PASS", "REVIEW", "FLAGGED"}
assert detect.run("Shipped it, 🏳️‍🌈", lex)[0]["FINGERPRINT"][0] == 100

for f in ["x-post/hooks.json", "x-profile/rubric.json"]:
    json.load(open(os.path.join(HERE, "..", f)))
assert sum(i["points"] for i in json.load(open(os.path.join(HERE, "..", "x-profile/rubric.json")))["items"]) == 100
print("ok")
