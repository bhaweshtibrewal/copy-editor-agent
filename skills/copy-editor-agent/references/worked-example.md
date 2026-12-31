# Worked example (invented)

Two drafts for a small accounting app: `drafts/setup.md` and `drafts/launch-post.md`.

## Sweep

```text
$ python3 scripts/slop_sweep.py scan drafts/
drafts/launch-post.md:3:12: 'seamless' -> rewrite by hand
drafts/launch-post.md:7:1: "In today's fast-paced world" -> rewrite by hand
2 hit(s)
checked 2 text(s), skipped 0 published
```

## Style pass

```text
$ python3 scripts/slop_sweep.py style drafts/
drafts/setup.md:4: doubled word: the the
drafts/setup.md:9: numeral under 10: 3 (style sheet: write 'three')
file set: inconsistent spelling: e-mail vs email
file set: mixed date formats: ISO (2026-01-31) in 1 file(s); day month (31 January 2026) in 1 file(s)
4 style flag(s). Flag only: fix by hand against the style sheet.
checked 2 text(s), skipped 0 published
```

## Consistency pass

The product term is "Ledger Sync" in one draft and "ledger sync" in the other. The style sheet says "Ledger Sync".
"Saves 4 hours a week" appears in the launch post with no source: listed for Fact Checker Agent, not checked here.

## Hand-back

```text
Must fix: doubled word (setup.md:4); "saves 4 hours a week" needs a source (sent to Fact Checker Agent)
Should fix: e-mail to email; dates to 31 January 2026 in prose; "3" to "three"; two stock phrases rewritten
Kept on purpose: none
Files changed: drafts/launch-post.md (backup drafts/launch-post.md.bak)
Ledger: one row added (product term capitalisation)
```
