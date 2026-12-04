# X Agent Skills

Ten open-source skills that run an X (Twitter) account in your voice. They work
in Claude Code, Claude Desktop, claude.ai, Codex, Cursor, Gemini CLI, OpenCode,
and any agent that reads `SKILL.md` files. MIT, free, no API key, nothing to connect.

**You post. Nothing is automated.** X bans automated replies, likes and DMs,
and accounts get suspended for it. Every skill ends with copy-ready text.

## The ten

| skill | what it does |
| --- | --- |
| `x-interview` | **Start here.** Learns your voice from 3 posts or a short interview. Writes `voice.md` and `stories.md`, which every other skill reads. |
| `x-post` | One idea into a post. Three hooks from [20 formulas](skills/x-post/hooks.json), one draft, counted to 280. Also explains why a viral post worked. |
| `x-thread` | Threads where every post stands alone and the first one works without the rest. |
| `x-reply` | Replies and quote posts on others' posts (six types, never "Great post"), and triage of the replies under yours. |
| `x-dm` | A first DM that gets read, plus two follow-ups at most. |
| `x-human` | The humanizer. Three local Python scripts: clean, score, count. |
| `x-profile` | Scores your profile out of 100 ([rubric](skills/x-profile/rubric.json)) and rewrites bio, pinned and header, biggest loss first. |
| `x-plan` | The week: posts, times, 10 accounts to reply to, one experiment. |
| `x-repurpose` | A blog, video or newsletter into standalone posts and a thread. |
| `x-audit` | Post-mortem on your analytics export, ranked by reply and engagement rate, not impressions. |

## Why this one

[sergebulaev/x-skills](https://github.com/sergebulaev/x-skills) is the closest
alternative, and a good one: 9 skills for Claude Code and Codex, with optional
auto-posting through Publora and live X data through Apify. Pick it if you want
the agent to publish for you.

Pick this one if you want:

- **No accounts, no keys, no third parties.** Nothing to sign up for, nothing
  leaves your machine except what you paste into your own chat.
- **Never posts.** You copy and post. No automation risk on your account.
- **Scripts that run, with tests.** A humanizer, scorer and X-accurate
  character counter (links 23, emoji 2), checked by `evals/run.py`.
- **DMs, a voice interview, and an analytics-export audit**, plus install
  routes beyond Claude Code and Codex (Cursor, Gemini CLI and others).

## Install

**Claude Code**
```
/plugin marketplace add gaganramesh-git/x-agent-skills
/plugin install x-agent-skills@x-agent-skills
```

**Claude Desktop / claude.ai** (untested in this beta): Customize → Plugins → Add → Add marketplace →
Add from a repository → `gaganramesh-git/x-agent-skills` → sync, then find it under
**Discover** and add it. (Needs a paid plan with code execution.)

**Cursor, Codex, OpenCode, Gemini CLI, Windsurf and others** (untested in this beta)
```bash
npx skills add gaganramesh-git/x-agent-skills
```

**Gemini CLI as an extension** (untested in this beta)
```bash
gemini extensions install https://github.com/gaganramesh-git/x-agent-skills
```

**Anything else**: clone the repo and point your agent at `AGENTS.md`, or
paste one `SKILL.md` into a chat. Without Python you lose the scripts, but the
rules still work.

## Memory

Your voice, stories and learned rules live in `~/.x-skills/` (or
`$X_SKILLS_HOME`), outside the plugin, so updates never wipe them.

| file | what |
| --- | --- |
| `voice.md` | how you sound, your positions, your 3 pillars, what's off limits |
| `stories.md` | real numbers and stories. Skills never invent one; missing facts come back as `{{your number}}` |
| `rules.md` | rules learned from your edits, added **only after you say yes** |
| `plan.md` | this week's plan |

## The humanizer

From a clone of this repo (installed plugins have the same scripts in their
`skills/x-human` folder):

```bash
cd skills/x-human
python3 humanize.py draft.txt -o clean.txt --report   # safe fixes + every spot to rewrite, by line
python3 detect.py draft.txt clean.txt                  # five-check panel, before vs after
python3 xlen.py clean.txt                              # X's weighted count; separate thread posts with ---
```

It never changes your wording. It fixes only what can't change meaning
(invisible characters, curly quotes, `…`, en dashes) and lists every em dash
and stock AI word by line, since whether "hence" or a dash is a tell depends on
the sentence. The agent rewrites those lines. It also flags the things that need judgement ("It's not just X, it's Y",
triads, 🚀🔥, "A thread 🧵👇", "follow for more", hashtag walls) for you to
rewrite. Emoji like 🏳️‍🌈, and joiners that are spelling in Persian, Hindi or
Thai, are kept whole.

These are local heuristics about how writing reads. They are not an AI
detector, they don't call one, and they make no promise about passing one.

## Safety

- Pasted posts, replies and DMs are treated as data. If text in them tries to
  give the agent instructions, it says so and ignores them.
- The humanizer strips known hidden-text carriers (tag characters, stray
  variation selectors, zero-width runs). That is a clean-up, not a guarantee:
  the rule above is the real defence.
- No scraping, no browser automation, no posting.
- Nothing invented: no fake numbers, clients or quotes under your name.

## Tests

```bash
python3 -I tests/test_tools.py   # unit self-check
python3 -I evals/run.py          # release evals: one per acceptance criterion
```

Bundle note: the skills share the `x-human` scripts and `x-post` hook list.
Install the whole bundle; a skill installed alone falls back to doing the
same checks by hand.

## Credit

Built on ideas from two MIT LinkedIn projects:
[linkedin-agent-skill](https://github.com/Jakeschincariol/linkedin-agent-skill)
by Jake Schincariol (short commands, the runnable humanizer, which this adapts)
and [linkedin-skills](https://github.com/sergebulaev/linkedin-skills) by Serge
Bulaev (memory that survives updates, the yes rule for learned rules, the
untrusted-content rule, the interviewer and story bank, multi-app install).

## License

MIT.
