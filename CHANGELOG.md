# Changelog

All notable changes to Copy Editor Agent are listed here. Versions follow semantic versioning.

## v0.5.5

- Fixed: a draft with an empty `status:` was skipped as published when the next line held a word such as "live" or "sent".
- Fixed: `apply` left a space before the full stop when it removed a filler at the end of a sentence ("We won .").
- Fixed: `apply --write` on a CSV with two columns of one name wrote the second column over the first. It stops now and writes nothing.
- Fixed: `style` asked for words in "5 GB", "3 ms", "$5" and "5 May 2026", against our own style sheet. It missed "We hired 5."
- Fixed: `style` read a heading and a bullet list without full stops as one long sentence. Code and front matter are left out there too.
- Fixed: `style` found "e-mail" beside "email" only when the file with the hyphen came first.
- Fixed: `voice_card.py` read bullets that begin with a star as running text and a ruled line as an empty paragraph.
- Fixed: `voice_card.py` said nothing about files it does not read, such as Word files. It counts them now.

## v0.5.4

- The public text no longer names specific AI tools: it says any AI assistant or agent.
- The checks on GitHub also run on Python 3.9, the Python that comes with a Mac.

## v0.5.3

- The page has a new title: "Copy Editor: sound like yourself, not like AI". What it runs in stands in the first line under it.
- New part "Make this agent better": how to report a wrong answer or change the text in the browser, without a terminal.
- `tools/check_repo.py` is the crew's current copy.

## v0.5.2

Found by an independent review. Update before you run `apply --write` on a folder you did not write yourself.

- Fixed: `apply --write` on a folder followed links and could rewrite a file outside that folder. Links are counted and not followed now. A link you name yourself is refused and a backup is never written through one.
- Fixed: a rules file named in `.crew/profile.md` was used without a word. In a folder from somebody else that is their file and one rule can turn a sentence round. The script says where the rules come from and `apply --write` stops until you name the file with `--rules`. **If you write with your own profile rules, add `--rules` to that line.**
- Fixed: `style` and `scan` could take minutes on long runs of hyphens, open links or backticks.
- Fixed: control codes and invisible characters in a draft went to your screen. They are written out now, for example as `\x1b`.

## v0.5.1

- Fixed: `slop_sweep.py scan` found listed words only as they stand in the list. "Leveraging", "seamlessly", "unlocks" and "comprehensive solutions" passed. The usual forms are flagged now and never changed for you. In the same 176,633 words of older human text the count stays at 14 hits. **`scan --fail` can turn red where it was green.**
- Said now: a rule of your own matches exactly what you wrote.

## v0.5.0

- New: `scripts/voice_card.py` measures your own pieces and shows where a draft leaves your range: sentence lengths, questions, commas,
  heavy paragraphs and long words you never used. The limits are your own lowest and highest values.
- New: `scan` finds sentence patterns, not only phrases: fake contrast, "serves as", "experts say", "this highlights", a comma with a
  trailing meaning clause, label bullets and others. 30 bad and 30 clean sentences are tests. In 176,633 words of older human text
  they gave 14 hits.
- Fixed: a text full of these patterns got "0 hit(s)" although the catalogue describes them. **`scan --fail` can turn red where it was green.**
  `--no-tells` brings the old behaviour back.
- New: `references/voice-card.md`, with a test on four old authors and what the card cannot tell.
- Changed: one author with one draft is the default. `SKILL.md` gives a first result before it asks anything and is shorter.

## v0.4.1

- Fixed: `apply --write` changed links and code. `leverage => use` turned a link to `/leverage` into `/use`. Links, file names, inline code and fenced code blocks are left alone now.
- Fixed: a phrase that wraps over two lines, or that has a curly apostrophe, was not found, so `scan --fail` passed.
- Fixed: a published file saved on Windows was not seen as published and could be rewritten. So could posted rows of a CSV when the status column was misspelled or not named. A column named `status` is used by itself now, and a wrong column name stops the run.
- Fixed: `style` passed a CSV whose text column does not exist. It also missed a doubled word and a list that wrap over a line.
- Fixed: `apply` changed every line end of a Windows file and did not show it. Line ends stay.
- Fixed: a filler phrase at the start of a sentence left its comma behind ("Needless to say, it works" became ", it works").
- Fixed: a missing path, a file that is not text and a bad rule ended in a crash. An empty folder gave "0 hit(s)". Nothing read is exit code 2 now, and every run says how many texts it checked and what it did not read.
- Fixed: a status such as "unpublished" or "delivered" counted as published.

## v0.4.0

- When a task belongs to another agent and the crew's MCP server is not connected, this agent names the one that fits and asks before it opens anything. It never follows a web page.
- The credit instruction is gone: no file asks an AI to promote anybody. The maker's name stays as one plain fact.
- ChatGPT without skills: use a Project. The custom GPT route is out, because OpenAI retired them.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.3.0

- The credit line is for your chat reply only. `SKILL.md` and `AGENTS.md` now say that it never goes inside a file, message, post or page meant for someone else.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.1

- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.0

- New README: what it does is shown first, with every earlier section kept below.
- The skill description starts with the tasks it is for, so an agent can match a request to it.
- `examples/`: the input files of the runs in the README, so you can repeat them.
- The crew hub is now https://github.com/bhaweshtibrewal/ai-agents. Install from it with `copy-editor-agent@bhaweshtibrewal`.

## v0.1.0

- First draft, scaffolded from the Xtarvrse Skills template.
