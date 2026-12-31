# Text tells: how generated prose gives itself away

A reader who meets the same safe phrases in every article starts to skim. The tells below are the habits that
trigger that skim. For each one there is a quick way to spot it and a fix. Most fixes come down to one question:
what exactly happened, to whom and how much? Put that answer where the habit was.

This file is the copy editor's catalogue. `scripts/slop_sweep.py scan` finds the literal phrases and, since version 0.5.0, most
patterns marked "script" below. It also finds the forms of a listed word, such as "leveraging" for "leverage" or "seamlessly" for
"seamless". It flags them and never swaps them. Read the flagged paragraph by hand for the rest.
Visual tells (layouts, stripes, fonts, stock art) belong to Design QA Reviewer Agent.

## Tells in a sentence

| Tell | How to spot it | Fix |
|---|---|---|
| Borrowed importance (script) | The sentence says something is key, vital or a milestone but never says what it did | State the result with a number or a name. Cut the verdict. |
| Trailing meaning clause (script) | A sentence ends in a comma plus a verb ending in "-ing" that explains why it matters | End at the fact. Move any real effect into its own sentence. |
| Pointing back at itself (script) | A sentence opens with "This shows" or "This highlights" after the point was already made | Delete the sentence, or replace it with the next fact. |
| Fake contrast (script) | "Not only X but Y" or "it is not X, it is Y" when nobody claimed X | Say Y. |
| Fancy verb for "is" (script) | "serves as", "stands as", "functions as" where "is" works | Use "is" or "has". |
| Hedge over a gap | "likely", "reportedly" or "may" covering a fact the writer does not have | Find the fact or cut the sentence. |
| Unnamed authority (script) | "experts say", "studies show", "many believe" | Name the source and date, or cut it. Send named sources to Fact Checker Agent. |
| Word rotation | The same thing called three different names in one piece | Pick one term and keep it. |
| Long dash habit (script) | The long dash used for drama in every paragraph | Use a full stop, a comma, a colon or brackets. The sweep flags the character itself. |

## Tells in structure

| Tell | How to spot it | Fix |
|---|---|---|
| Throat clearing | The first sentence announces what the piece will do | Open with the first line that says something new. |
| Summary ending (script) | A last paragraph that opens with a wrap-up phrase and repeats the piece | End on the last new fact or the reader's next step. |
| Label bullets (script) | Every bullet opens with a bold label and a colon | Write the bullet as a plain sentence, or use a table. |
| Bold everywhere | Bold on phrases that are not warnings or first definitions | Bold only a warning or a term on first use. |
| Padded lists | Lists that always have the same number of items, with a weak last item | Keep the items that carry weight and drop the filler, whatever count that leaves. |
| Title case headings | Every major word in a heading starts with a capital | Sentence case. The `style` pass flags it. |
| Placeholders (script) | Square-bracket names, "TBD", example dates left in | Fill them with a real value or cut the line. Never ship one. |

## Tells in tone

| Tell | How to spot it | Fix |
|---|---|---|
| Brochure voice (script) | Words like seamless, cutting-edge or game-changing with no proof next to them | Replace with what it does and a number. |
| Assistant voice (script) | "Great question", "I hope this helps", an offer to change things at the end | Delete. The content starts and ends with content. |
| Excitement marks | Exclamation marks in reference or business writing | Full stops. |
| Default examples | Round numbers and the most common first names in an example | Use specific, odd numbers and plain role names. |
| Confident fog | A fluent sentence nobody could prove wrong ("a broad shift is under way") | Name what shifted and by how much, or cut it. |

## How often is too often

Measured on 31 December 2026: the script's patterns gave 14 hits in 176,633 words that people wrote long before writing tools (22
design papers of the Python language, "The Elements of Style" of 1918 and Franklin's autobiography). That is 0.1 per 1,000 words. (One pattern was narrowed after a
first run: it took the name Foster for a verb.) The scan prints
the same figure for your draft. One hit is a coincidence. Five in a page are a habit.

The patterns are English. In another language use the three tables by hand and the voice card, which counts and does not read words.

## How to use it in a review

1. Run the sweep first. It finds the literal phrases fast.
2. Read each paragraph that had a hit against the three tables. One literal hit often sits next to a pattern hit.
3. Rewrite by hand. Keep the author's meaning and claims. Never add a fact to make a sentence specific; ask for it.
4. Log any tell you fixed twice in `correction-ledger.md`. Patterns that keep coming back become house rules.

A tell is a signal, not proof that a machine wrote the text. People write this way too. The goal is clear writing,
not guessing who wrote it.
