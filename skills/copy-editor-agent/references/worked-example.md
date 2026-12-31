# Worked examples (invented)

## 1. A freelancer and a text that sounds like nobody

Theo Brandt writes a short note every month. Five of his own notes are in `examples/own` of the repo. A chat wrote the sixth:

```text
# Client onboarding

Effective client onboarding serves as the foundation of every successful long-term business relationship, and organisations that invest in a structured process consistently achieve better outcomes across the entire customer lifecycle.

By establishing clear expectations at the beginning of the engagement, freelancers can significantly reduce misunderstandings while simultaneously strengthening trust, highlighting their commitment to professional excellence. Experts agree that a comprehensive welcome document plays a crucial role in this process.

It isn't just a formality, it's a strategic advantage. Implementing a standardised checklist ensures consistency, improves communication and creates a memorable experience that encourages clients to return.
```

```text
$ python3 S/slop_sweep.py scan own-draft.md
own-draft.md:3:29: 'serves as the' -> fancy verb for is: use is or has
own-draft.md:5:227: 'Experts agree' -> unnamed authority: name the source or cut it
own-draft.md:5:167: ', highlighting their commitment to professional excellence.' -> trailing meaning clause: end at the fact
own-draft.md:5:279: 'plays a crucial role' -> borrowed importance: say what it did
own-draft.md:7:4: "isn't just a formality, it's" -> fake contrast: say only what is true
5 hit(s)
5 of them are sentence patterns: 50.5 per 1,000 words. Older human texts: 0.1
checked 1 text(s), skipped 0 published
$ python3 S/voice_card.py own --draft own-draft.md
measured 5 of your pieces, 466 words
OUTSIDE  words in a typical sentence: 18. Yours: 6 to 8
OUTSIDE  difference between a short and a long sentence: 21. Yours: 8 to 13
OUTSIDE  sentences of 6 words or fewer, in 100: 0. Yours: 27 to 71
OUTSIDE  sentences over 25 words, in 100: 20. Yours: 0 to 0
OUTSIDE  questions in 100 sentences: 0. Yours: 9 to 23
OUTSIDE  line 3: 30 words per sentence. Your heaviest paragraph has 12: "Effective client onboarding serves as the foundation of ever..."
OUTSIDE  line 5: 20 words per sentence. Your heaviest paragraph has 12: "By establishing clear expectations at the beginning of the e..."
look at  long words you never used in these pieces: process, effective, onboarding, serves, foundation, successful, long-term, business, relationship, organisations, invest, structured, consistently, achieve, better
7 places outside your own range: this does not read like you
```

Cutting the five phrases would leave three paragraphs that say nothing. So the editor asks one question: "When did a missing welcome page
cost you something?" Theo answers: "A client wanted a sixth round. He thought it was free and I had
never said it was not. Now I send one page on day one: what you get, how many rounds, when I answer mail. Not everybody reads it, but by the
third round I can point at it and nobody argues." That is the text:

```text
# The page I send on day one

A client once asked me for a sixth round of changes. He thought they were free. I'd never told him they weren't.

Now I send one page on day one. It says what you get, how many rounds are in the price and when I answer mail.

Does everybody read it? No. But when the third round comes I can point at it, and nobody argues with a page they've had since Monday.

Write yours tonight. Start with the thing you had to explain last time.
```

```text
$ python3 S/voice_card.py own --draft own-after.md
measured 5 of your pieces, 466 words
OUTSIDE  difference between a short and a long sentence: 18. Yours: 8 to 13
look at  long words you never used in these pieces: thought, weren't, rounds, answer, everybody, argues, they've, monday, explain
1 place(s) outside your own range: one or two are normal, even for your own next piece
```

Every fact in it came from Theo.

## 2. Two drafts for a small accounting app

The files: `drafts/setup.md` and `drafts/launch-post.md`.

### Sweep

```text
$ python3 scripts/slop_sweep.py scan drafts/
drafts/launch-post.md:3:12: 'seamless' -> rewrite by hand
drafts/launch-post.md:7:1: "In today's fast-paced world" -> rewrite by hand
2 hit(s)
checked 2 text(s), skipped 0 published
```

### Style pass

```text
$ python3 scripts/slop_sweep.py style drafts/
drafts/setup.md:4: doubled word: the the
drafts/setup.md:9: numeral under 10: 3 (style sheet: write 'three')
file set: inconsistent spelling: e-mail vs email
file set: mixed date formats: ISO (2026-01-31) in 1 file(s); day month (31 January 2026) in 1 file(s)
4 style flag(s). Flag only: fix by hand against the style sheet.
checked 2 text(s), skipped 0 published
```

### Consistency pass

The product term is "Ledger Sync" in one draft and "ledger sync" in the other. The style sheet says "Ledger Sync".
"Saves 4 hours a week" appears in the launch post with no source: listed for Fact Checker Agent, not checked here.

### Hand-back

```text
Must fix: doubled word (setup.md:4); "saves 4 hours a week" needs a source (sent to Fact Checker Agent)
Should fix: e-mail to email; dates to 31 January 2026 in prose; "3" to "three"; two stock phrases rewritten
Kept on purpose: none
Files changed: drafts/launch-post.md (backup drafts/launch-post.md.bak)
Ledger: one row added (product term capitalisation)
```
