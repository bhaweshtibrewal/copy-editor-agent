# House style sheet

A style sheet records the choices a piece must follow so every writer and reviewer makes the same call. Fill it once,
keep it next to the content and run `slop_sweep.py style` against it.

| Topic | House choice (example) |
|---|---|
| Spelling variant | British (colour, organise, licence as a noun) |
| Numbers | words for one to nine, numerals from 10; always numerals with units (5 GB, 3 ms) |
| Dates | 31 January 2026 in prose; 2026-01-31 in tables and file names |
| Times | 14:30 IST, 24-hour clock, zone always named |
| Product terms | the exact capitalisation of each product term, with a "never" column |
| List punctuation | no full stop on fragments; full stops when each item is a sentence |
| Comma style | no comma before the final "and" or "or" in a list |
| Headline case | sentence case |
| Abbreviations | spell out on first use, then the short form |
| Banned words | the crew's stock-phrase list in `slop_sweep.py` plus your additions |

## House writing defaults (configurable)

These are the crew's starting defaults for any prose. They are a house style, not universal law. A team with its own
guide changes any line here, and the other writing members follow this sheet. This sheet is the one canonical copy:
UX Writer Agent, Head of Content Agent and Technical Writer Agent restate the parts their surface needs and point here.

1. **Outcome first.** Open with what the reader gets or must do. Background comes after, if at all.
2. **Short, plain sentences.** One idea per sentence. Aim under 20 words. The `style` pass flags anything over 30.
3. **Define a term on first use.** Spell out an abbreviation once, then use the short form.
4. **Write for a smart outsider.** Someone sharp who does not work here should follow every line without a glossary.
5. **No long dashes.** Use a full stop, comma, colon or brackets. The sweep flags the character.
6. **No comma before the final "and" or "or" in a list.** The `style` pass flags it. Turn it off with
   `--serial-comma off` if your house prefers the other way.
7. **No hype words.** Claims carry a number, a name or a demo. The stock-phrase list flags the usual offenders.
8. **Sentence case headings.** `--headings off` if your house uses title case.
9. **One term per thing.** Keep a product or feature name identical from start to end.

To change a default, edit the line here with the reason and the date. Then tell the other writing members.

## Build one from published copy

1. Collect ten to twenty recent published pieces.
2. Run `python3 scripts/slop_sweep.py style <folder> --numbers off`. The "inconsistent spelling" and "mixed date
   formats" flags show where the house has not chosen yet.
3. For each split, count which form appears more often and pick it, unless the owner prefers the other.
4. Write the choice in the table and date it.
5. Re-run with the numbers rule on to see what new copy must change.

The style pass only flags. A person fixes each line by hand.

## Profile keys for the house defaults

Writing members read the same two keys from `.crew/profile.md`, so one answer changes the whole crew:

- `long_dash`: `flag` (default) or `allow`. With `allow`, the sweep stops flagging the long dash.
- `serial_comma`: `flag` (default) or `off`. With `off`, the style pass stops flagging a comma before the final
  "and" or "or".

A command-line flag always wins over the profile for a single run. This sheet stays the one canonical copy of the
house writing defaults; other members point here.
